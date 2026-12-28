from __future__ import annotations

import asyncio
import os
import getpass

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession

load_dotenv()


async def main() -> None:
    api_id = os.getenv("TELEGRAM_API_ID", "").strip()
    api_hash = os.getenv("TELEGRAM_API_HASH", "").strip()
    if not api_id or not api_hash:
        raise SystemExit("Set TELEGRAM_API_ID and TELEGRAM_API_HASH in your local .env first.")

    phone = input("Telegram phone number (with country code): ").strip()
    client = TelegramClient(StringSession(), int(api_id), api_hash)
    await client.connect()
    try:
        await client.send_code_request(phone)
        code = getpass.getpass("Telegram login code (hidden): ").strip()
        try:
            await client.sign_in(phone=phone, code=code)
        except Exception as exc:
            if exc.__class__.__name__ != "SessionPasswordNeededError":
                raise
            password = getpass.getpass("Telegram 2-step verification password (hidden): ")
            await client.sign_in(password=password)
        print("\nSESSION STRING (copy directly to your host secret manager; never commit or share it):\n")
        print(client.session.save())
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
