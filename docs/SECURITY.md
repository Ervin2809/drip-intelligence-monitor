# Security checklist

- Keep this repository private once the initial setup is complete.
- Never commit `.env`, `.session`, session strings, bot tokens, API hashes, OTPs, or 2FA passwords.
- A Telethon session grants access to the Telegram account. Store it only as an encrypted secret in the hosting provider. Revoke it from Telegram Settings → Devices if exposed.
- Use a separate bot token for outbound delivery; rotate it with @BotFather if exposed.
- Restrict the source reader to the single configured source chat.
- Do not forward private messages or unrelated chats.
- Keep product link mapping explicit. Never infer a store URL from an unverified source link.
