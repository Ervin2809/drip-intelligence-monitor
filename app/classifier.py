from __future__ import annotations

import re

RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("restored", ("normal kembali", "sudah normal", "fixed", "restored", "sudah bisa", "aktif kembali")),
    ("price_update", ("harga naik", "harga turun", "update harga", "price update", "price changed")),
    ("stock_update", ("stok", "stock", "ready", "habis", "sold out", "restock")),
    ("new_product", ("produk baru", "new product", "rilis", "launch", "released")),
)


def classify(text: str) -> str:
    normalized = re.sub(r"\\s+", " ", text.casefold())
    # Only label maintenance when Drip explicitly uses that word.
    if re.search(r"\\bmaintenance\\b", normalized):
        return "maintenance"
    for category, keywords in RULES:
        if any(keyword in normalized for keyword in keywords):
            return category
    return "other"
