from __future__ import annotations

import json
import re
from urllib.parse import urlparse

STORE_LINKS = "AL-STORE: https://al-store.biz.id | ALXITTER: https://alxitter.web.id"
URL_PATTERN = re.compile(r"(?i)(?:https?://|www\\.)[^\\s<>\\]]+")


def load_mapping(raw: str) -> dict[str, dict[str, str]]:
    if not raw.strip():
        return {}
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("PRODUCT_LINK_MAP_JSON must be a JSON object")
    return value


def resolve_product_link(text: str, mapping: dict[str, dict[str, str]], target: str) -> str | None:
    normalized = text.casefold()
    for product_key, destinations in mapping.items():
        if product_key.casefold() in normalized:
            candidate = destinations.get(target)
            if candidate and _is_safe_store_url(candidate):
                return candidate
    return None


def rewrite_all_links(text: str) -> str:
    # Replace every URL supplied by Drip with both owned storefront entry points.
    return URL_PATTERN.sub(STORE_LINKS, text)


def _is_safe_store_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme == "https" and parsed.netloc in {"al-store.biz.id", "www.al-store.biz.id", "alxitter.web.id", "www.alxitter.web.id"}
