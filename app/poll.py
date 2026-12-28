from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession

from app.classifier import classify
from app.links import load_mapping, resolve_product_link, rewrite_all_links

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper(), format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("drip-poller")
STATE_PATH = Path(os.getenv("STATE_PATH", "data/seen.json"))


def required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def load_state() -> dict:
    if not STATE_PATH.exists():
        return {"last_message_id": 0, "baseline_initialized": False}
    data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    return {"last_message_id": int(data.get("last_message_id", 0)), "baseline_initialized": bool(data.get("baseline_initialized", False))}


def save_state(last_id: int, baseline_initialized: bool = True) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(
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
            if body:
                category = classify(body)
                labels = {
                    "new_product": "🆕 PRODUK BARU",
                    "maintenance": "🛠 MAINTENANCE",
                    "restored": "✅ NORMAL KEMBALI",
                    "price_update": "💰 UPDATE HARGA",
                    "stock_update": "📦 UPDATE STOK",
                    "other": "📢 INFO DRIP",
                }
                # Replace every Drip URL before forwarding; do not expose source links.
                safe_body = rewrite_all_links(body)
                output = f"{labels[category]}\n\n{safe_body}"
                links = []
                for target, label in (("al_store", "AL-STORE"), ("alxitter", "ALXITTER")):
                    product_link = resolve_product_link(body, mapping, target)
                    if product_link:
                        links.append(f"🛒 Link {label}: {product_link}")
                if links:
                    output += "\n\n" + "\n".join(links)
                elif category == "new_product":
                    output += "\n\n⚠️ Link toko belum dipetakan. Jangan gunakan link tebakan."
                await send(bot, token, destination, output)
                await asyncio.sleep(3.2)
                log.info("Forwarded source message %s to shared destination", message_id)
            last_id = message_id
            save_state(last_id)
        log.info("Poll complete; latest processed message id=%s", last_id)
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
