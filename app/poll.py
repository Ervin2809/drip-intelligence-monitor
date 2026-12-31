from __future__ import annotations

import asyncio
import json
import logging
import io
import os
from pathlib import Path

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


async def send_media(bot: httpx.AsyncClient, token: str, source_chat_id: str, chat_id: str, message_id: int, caption: str) -> None:
    # Telegram copyMessage copies media server-side (no download/re-upload) and lets us
    # replace the caption with the translated and link-rewritten text.
    url = f"https://api.telegram.org/bot{token}/copyMessage"
    response = await bot.post(
        url,
        json={
            "chat_id": chat_id,
            "from_chat_id": source_chat_id,
            "message_id": message_id,
            "caption": caption[:1024],
            "disable_notification": False,
        },
    )
    body = response.json()
    if response.status_code >= 400 or not body.get("ok"):
        raise RuntimeError(
            "Telegram copyMessage failed. The bot must have access to the Drip source chat. "
            f"API response: {body}"
        )
    log.info("Copied media message %s with translated/rewritten caption (no download)", message_id)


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

        # Always prioritize the newest five unseen announcements so an old media item cannot block newer posts.
        messages = await client.get_messages(entity, limit=5, min_id=last_id)
        for message in reversed(messages):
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
                    await send_media(bot, token, source_raw, destination, message_id, output)
                    if not body:
                        log.info("Media-only source message %s copied without downloading", message_id)
                elif output:
                    await send(bot, token, destination, output)
                await asyncio.sleep(3.2)
                log.info("Forwarded source message %s (media=%s) to shared destination", message_id, has_media)
            last_id = message_id
            save_state(last_id)
        log.info("Poll complete; latest processed message id=%s", last_id)

        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
