# Drip Intelligence Monitor

Private-by-design monitoring service for Drip Telegram announcements.

## Current scope
- Reads a source Telegram group using an authorized Telegram **user account** (MTProto), because a bot account cannot read a group it has not joined.
- Classifies announcements: new product, maintenance, restored, price, stock, or other.
- Rewrites only links explicitly configured in `PRODUCT_LINK_MAP_JSON`. Unknown products are never guessed.
- Sends approved announcements to a Telegram destination using a separate Telegram bot.
- Includes health checks and duplicate-message protection.

WhatsApp Channel publishing is intentionally not enabled yet. It needs a verified, supported publishing integration before it can be promised.

## Important hosting note
The MTProto listener needs a continuously running process and persistent session storage. Cloudflare Workers alone are not used as the always-on listener. Deploy the listener to a persistent container/worker host with durable encrypted secrets and storage. A sleeping/free host will miss real-time delivery while asleep (Telegram may later catch up, but that is not real-time).

## Security
- Never commit `.env`, Telegram `.session` files, or session strings.
- A Telegram session string is equivalent to account access. Store it only as a protected deployment secret. If exposed, revoke the session in Telegram Settings → Devices.
- Use a dedicated Telegram bot for outbound messages. Add it as an administrator to your own destination group/channel with permission to post.
- Do not send API hashes, OTPs, passwords, bot tokens, or session strings in ChatGPT.

## Setup
1. Create Telegram API credentials at https://my.telegram.org (API ID and API hash).
2. Create an outbound bot with @BotFather and add it to your own destination group/channel.
3. Install Python 3.11+ and dependencies: `pip install -r requirements.txt`.
4. Copy `.env.example` to `.env`, fill in credentials locally, and set the source chat identifier.
5. Generate a session locally with `python scripts/create_session.py`; store the printed session string as `TELEGRAM_SESSION_STRING` in your host's secret manager. Never paste it into GitHub or chat.
6. Configure product mappings as JSON in `PRODUCT_LINK_MAP_JSON`.
7. Run: `python -m app.main`.

## Product link mapping
Example:
```json
{
  "rezz": {
    "al_store": "https://al-store.biz.id/...",
    "alxitter": "https://alxitter.web.id/..."
  }
}
```
The service chooses the destination URL by `STORE_TARGET` (`al_store` or `alxitter`). Add a mapping only after confirming the exact product URL.

## Environment
See `.env.example`. The app refuses to start if required credentials are missing.

## Status
Initial project scaffold. Live Telegram authentication, source group selection, product URL mappings, persistent hosting, and end-to-end delivery still need configuration and testing.