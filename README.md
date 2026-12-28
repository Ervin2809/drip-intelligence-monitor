# Drip Intelligence Monitor

Scheduled Telegram announcement monitor for the Drip source group.

## What is prepared
- Reads announcements with the user's authorized Telegram account through MTProto.
- Checks for new messages every five minutes using GitHub Actions (scheduled runs can be delayed; this is not real-time).
- Classifies new products, maintenance, restored service, price changes, stock changes, and other notices.
- Sends each announcement to both configured destinations: AL-STORE and ALXITTER.
- Adds a store link only when an exact product mapping has been configured. Unknown product URLs are never guessed.
- Saves the latest processed source message ID in `data/seen.json` to prevent routine duplicates.

WhatsApp Channel publishing is not configured. A supported publishing route must be verified first.

## GitHub Actions secrets required

In the repository, open **Settings → Secrets and variables → Actions → New repository secret** and add:

- `TELEGRAM_API_ID` — API ID from my.telegram.org
- `TELEGRAM_API_HASH` — API hash from my.telegram.org
- `TELEGRAM_SESSION_STRING` — generated locally after the account owner completes Telegram login and OTP
- `SOURCE_CHAT_ID` — numeric ID of the Drip source group/channel (often starts with `-100`)
- `TELEGRAM_BOT_TOKEN` — token from @BotFather for the outbound bot
- `TELEGRAM_ALSTORE_CHAT_ID` — destination group ID for AL-STORE
- `TELEGRAM_ALXITTER_CHAT_ID` — destination group ID for ALXITTER
- `PRODUCT_LINK_MAP_JSON` — JSON mapping of product names to verified links for both stores

Example mapping (replace the example URLs with the exact product URLs):
```json
{
  "rezz": {
    "al_store": "https://al-store.biz.id/EXACT-PRODUCT-PATH",
    "alxitter": "https://alxitter.web.id/EXACT-PRODUCT-PATH"
  }
}
```

Never paste OTPs, passwords, API hashes, bot tokens, or session strings into ChatGPT or commit them to repository files. A Telegram session string grants access to the account; keep it only in GitHub Actions secrets and revoke the session in Telegram Settings → Devices if it is exposed.

## Run
After all secrets are configured, open **Actions → Drip announcement monitor → Run workflow** for the first manual test. The workflow also runs on a five-minute schedule, subject to GitHub Actions scheduling delays.

The outbound bot must be added to both destination groups with permission to post. The personal Telegram account used for MTProto must already be a member of the Drip source group and able to read announcements.

## Limitations and current status
This repository contains the scheduled polling implementation, but it is NOT live until Telegram authentication, source/destination IDs, bot permissions, verified product mappings, and an end-to-end test are complete. GitHub Actions is periodic polling, not an always-on listener; notifications may arrive late. WhatsApp is not implemented.
