from __future__ import annotations

import asyncio
import json
import logging
import io
import os
from pathlib import Path
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession

from app.classifier import classify
from app.links import load_mapping, resolve_product_link, rewrite_all_links
from app.translate import translate_to_indonesian

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper(), format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("drip-poller")
STATE_PATH = Path(os.getenv("STATE_PATH", "data/seen.json"))
BROADCAST_STATE_PATH = Path(os.getenv("BROADCAST_STATE_PATH", "data/broadcast_seen.json"))


def required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def load_state(path: Path = STATE_PATH) -> dict:
    if not path.exists():
        return {"last_message_id": 0, "baseline_initialized": False}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {"last_message_id": int(data.get("last_message_id", 0)), "baseline_initialized": bool(data.get("baseline_initialized", False))}


def save_state(last_id: int, baseline_initialized: bool = True, path: Path = STATE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"last_message_id": last_id, "baseline_initialized": baseline_initialized}, indent=2) + "\n",
        encoding="utf-8",
    )


async def send(bot: httpx.AsyncClient, token: str, chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    for attempt in range(8):
        response = await bot.post(
            url,
            json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
        )
        body = response.json()
        if response.status_code == 429:
            retry_after = int(body.get("parameters", {}).get("retry_after", 5))
            wait_for = max(retry_after, 3)
            log.warning("Telegram rate limit; waiting %s seconds before retry", wait_for)
            await asyncio.sleep(wait_for)
            continue
        response.raise_for_status()
        if not body.get("ok"):
            raise RuntimeError(f"Telegram Bot API rejected message: {body}")
        return
    raise RuntimeError("Telegram rate limit persisted after retries; will resume on next run.")


async def send_media(bot: httpx.AsyncClient, client: TelegramClient, token: str, chat_id: str, message, caption: str) -> None:
    buffer = io.BytesIO()
    downloaded = await client.download_media(message, file=buffer)
    if not downloaded:
        raise RuntimeError(f"Could not download source media for message {message.id}")
    buffer.seek(0)
    if message.photo:
        method, field, filename, mime = "sendPhoto", "photo", f"drip-{message.id}.jpg", "image/jpeg"
    elif message.video:
        method, field, filename, mime = "sendVideo", "video", f"drip-{message.id}.mp4", "video/mp4"
    else:
        mime = getattr(message.document, "mime_type", None) or "application/octet-stream"
        if mime.startswith("video/"):
            method, field, filename = "sendVideo", "video", f"drip-{message.id}"
        elif mime.startswith("image/"):
            method, field, filename = "sendPhoto", "photo", f"drip-{message.id}"
        else:
            method, field, filename = "sendDocument", "document", f"drip-{message.id}"
    url = f"https://api.telegram.org/bot{token}/{method}"
    files = {field: (filename, buffer.getvalue(), mime)}
    data = {"chat_id": chat_id}
    if caption:
        data["caption"] = caption[:1024]
    for _ in range(8):
        response = await bot.post(url, data=data, files=files)
        result = response.json()
        if response.status_code == 429:
            wait_for = max(int(result.get("parameters", {}).get("retry_after", 5)), 3)
            log.warning("Telegram media rate limit; waiting %s seconds", wait_for)
            await asyncio.sleep(wait_for)
            continue
        response.raise_for_status()
        if not result.get("ok"):
            raise RuntimeError(f"Telegram Bot API rejected media: {result}")
        if len(caption) > 1024:
            await send(bot, token, chat_id, caption[1024:])
        return
    raise RuntimeError("Telegram media rate limit persisted after retries.")


async def main() -> None:
    api_id = int(required("TELEGRAM_API_ID"))
    api_hash = required("TELEGRAM_API_HASH")
    session = required("TELEGRAM_SESSION_STRING")
    source_raw = required("SOURCE_CHAT_ID")
    source = int(source_raw) if source_raw.lstrip("-").isdigit() else source_raw
    token = required("TELEGRAM_BOT_TOKEN")
    destination = required("TELEGRAM_DESTINATION_CHAT_ID")
    mapping = load_mapping(os.getenv("PRODUCT_LINK_MAP_JSON", "{}"))
    state = load_state()
    last_id = state["last_message_id"]

    client = TelegramClient(StringSession(session), api_id, api_hash)
    async with httpx.AsyncClient(timeout=25) as bot:
        await client.start()
        entity = await client.get_entity(source)
        if not state.get("baseline_initialized", False):
            latest = await client.get_messages(entity, limit=1)
            latest_id = int(latest[0].id) if latest else last_id
            save_state(latest_id, baseline_initialized=True)
            log.info("Initialized live-monitor baseline at message id=%s; skipped existing messages", latest_id)
            await client.disconnect()
            return

        messages = await client.get_messages(entity, limit=100, min_id=last_id)
        # Keep each run below Telegram group rate limits; remaining messages continue next scheduled run.
        for message in list(reversed(messages))[:15]:
            message_id = int(message.id)
            body = (message.raw_text or "").strip()
            has_media = bool(message.media)
            if body or has_media:
                category = classify(body) if body else "other"
                labels = {
                    "new_product": "🆕 PRODUK BARU",
                    "maintenance": "🛠 MAINTENANCE",
                    "restored": "✅ NORMAL KEMBALI",
                    "price_update": "💰 UPDATE HARGA",
                    "stock_update": "📦 UPDATE STOK",
                    "other": "📢 INFO DRIP",
                }
                safe_body = rewrite_all_links(body) if body else ""
                if safe_body:
                    safe_body = await translate_to_indonesian(bot, safe_body)
                output = f"{labels[category]}\n\n{safe_body}".strip()
                links = []
                for target, label in (("al_store", "AL-STORE"), ("alxitter", "ALXITTER")):
                    product_link = resolve_product_link(body, mapping, target) if body else None
                    if product_link:
                        links.append(f"🛒 Link {label}: {product_link}")
                if links:
                    output += "\n\n" + "\n".join(links)
                elif category == "new_product":
                    output += "\n\n⚠️ Link toko belum dipetakan. Jangan gunakan link tebakan."
                if has_media:
                    await send_media(bot, client, token, destination, message, output)
                elif output:
                    await send(bot, token, destination, output)
                await asyncio.sleep(3.2)
                log.info("Forwarded source message %s (media=%s) to shared destination", message_id, has_media)
            last_id = message_id
            save_state(last_id)
        log.info("Poll complete; latest processed message id=%s", last_id)

        # Mirror every new message visible in the Informasi Al destination group.
        # A separate cursor keeps this independent from the Drip source monitor.
        broadcast_state = load_state(BROADCAST_STATE_PATH)
        broadcast_last_id = broadcast_state["last_message_id"]
        destination_entity = await client.get_entity(int(destination) if destination.lstrip("-").isdigit() else destination)
        if not broadcast_state.get("baseline_initialized", False):
            latest_destination = await client.get_messages(destination_entity, limit=1)
            latest_destination_id = int(latest_destination[0].id) if latest_destination else broadcast_last_id
            save_state(latest_destination_id, True, BROADCAST_STATE_PATH)
            log.info("Initialized Informasi Al Broadcast cursor at message id=%s; skipped existing group messages", latest_destination_id)
        else:
            service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
            if not service_key:
                log.warning("Informasi Al -> Broadcast sync paused: add SUPABASE_SERVICE_ROLE_KEY; cursor was not advanced")
            else:
                new_group_messages = await client.get_messages(destination_entity, limit=100, min_id=broadcast_last_id)
                for group_message in reversed(new_group_messages):
                    group_message_id = int(group_message.id)
                    group_text = (group_message.raw_text or "").strip()
                    if not group_text and group_message.media:
                        group_text = "Ada lampiran foto/video dari grup Informasi Al. Buka pesan sumber untuk melihat media."
                    if group_text:
                        group_link = f"https://t.me/c/{str(destination).replace('-100', '')}/{group_message_id}"
                        base_url = os.getenv("SUPABASE_URL", "https://ajtlmaltpzxduqzgfvum.supabase.co").rstrip("/")
                        response = await bot.post(
                            f"{base_url}/rest/v1/broadcasts?on_conflict=external_id",
                            headers={
                                "apikey": service_key,
                                "Authorization": f"Bearer {service_key}",
                                "Prefer": "resolution=ignore-duplicates,return=minimal",
                                "Content-Type": "application/json",
                            },
                            json={
                                "app": "ALL",
                                "category": "telegram",
                                "title": "Informasi Al",
                                "message": group_text[:5000],
                                "link_url": group_link,
                                "status": "published",
                                "published_at": datetime.now(timezone.utc).isoformat(),
                                "external_id": f"informasi-al:{destination}:{group_message_id}",
                            },
                        )
                        response.raise_for_status()
                        log.info("Mirrored Informasi Al message %s to Broadcast", group_message_id)
                    broadcast_last_id = group_message_id
                    save_state(broadcast_last_id, True, BROADCAST_STATE_PATH)
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
