from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.sessions import StringSession

from app.classifier import classify
from app.links import load_mapping, resolve_product_link
from app.storage import Store

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("drip-monitor")


def required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


async def main() -> None:
    api_id = int(required("TELEGRAM_API_ID"))
    api_hash = required("TELEGRAM_API_HASH")
    session_string = required("TELEGRAM_SESSION_STRING")
    source_chat_id = required("SOURCE_CHAT_ID")
    bot_token = required("TELEGRAM_BOT_TOKEN")
    destination_id = required("TELEGRAM_DESTINATION_CHAT_ID")
    store_target = os.getenv("STORE_TARGET", "al_store").strip().lower()
    if store_target not in {"al_store", "alxitter"}:
        raise RuntimeError("STORE_TARGET must be al_store or alxitter")

    mapping = load_mapping(os.getenv("PRODUCT_LINK_MAP_JSON", "{}"))
    database = Store(os.getenv("DATABASE_PATH", "data/monitor.sqlite3"))
    client = TelegramClient(StringSession(session_string), api_id, api_hash)
    bot_api = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    async with httpx.AsyncClient(timeout=20) as http:
        @client.on(events.NewMessage(chats=int(source_chat_id)))
        async def on_new_message(event):
            text = (event.raw_text or "").strip()
            if not text:
                return
            chat_key = str(event.chat_id)
            message_id = int(event.id)
            if database.already_seen(chat_key, message_id):
                return

            category = classify(text)
            product_url = resolve_product_link(text, mapping, store_target)
            original_url = f"https://t.me/c/{str(event.chat_id).replace('-100', '')}/{message_id}"
            header = {
                "new_product": "🆕 PRODUK BARU",
                "maintenance": "🛠 MAINTENANCE",
                "restored": "✅ NORMAL KEMBALI",
                "price_update": "💰 UPDATE HARGA",
                "stock_update": "📦 UPDATE STOK",
                "other": "📢 INFO DRIP",
            }[category]
            output = f"{header}\n\n{text}\n"
            if product_url:
                output += f"\n🛒 Link toko: {product_url}"
            elif category == "new_product":
                output += "\n⚠️ Link toko belum dipetakan. Perlu ditambahkan setelah URL produk dipastikan."
            output += f"\n\nSumber: {original_url}"

            response = await http.post(
                bot_api,
                json={
                    "chat_id": destination_id,
                    "text": output,
                    "disable_web_page_preview": True,
                },
            )
            response.raise_for_status()
            body = response.json()
            if not body.get("ok"):
                raise RuntimeError(f"Telegram Bot API error: {body}")
            database.mark_seen(chat_key, message_id, category)
            log.info("Delivered source message %s as %s", message_id, category)

        await client.start()
        me = await client.get_me()
        log.info("Monitor connected as Telegram user id=%s", me.id)
        log.info("Listening to source chat id=%s; destination=%s", source_chat_id, destination_id)
        await client.run_until_disconnected()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
