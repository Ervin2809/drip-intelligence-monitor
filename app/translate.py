from __future__ import annotations

import logging

import httpx

log = logging.getLogger("drip-poller")


async def translate_to_indonesian(client: httpx.AsyncClient, text: str) -> str:
    """Translate announcement text to Indonesian; keep original if the service is unavailable."""
    if not text.strip():
        return text
    try:
        response = await client.get(
            "https://translate.googleapis.com/translate_a/single",
            params={"client": "gtx", "sl": "auto", "tl": "id", "dt": "t", "q": text},
            timeout=18,
        )
        response.raise_for_status()
        payload = response.json()
        translated = "".join(part[0] for part in payload[0] if part and part[0])
        return translated.strip() or text
    except (httpx.HTTPError, ValueError, TypeError, IndexError) as exc:
        log.warning("Indonesian translation unavailable; keeping source text: %s", exc)
        return text
