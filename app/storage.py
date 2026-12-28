from __future__ import annotations

import os
import sqlite3
from pathlib import Path


class Store:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS seen_messages (
                source_chat_id TEXT NOT NULL,
                message_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                delivered_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (source_chat_id, message_id)
            )
        """)
        self.db.commit()

    def already_seen(self, source_chat_id: str, message_id: int) -> bool:
        row = self.db.execute(
            "SELECT 1 FROM seen_messages WHERE source_chat_id=? AND message_id=?",
            (source_chat_id, message_id),
        ).fetchone()
        return row is not None

    def mark_seen(self, source_chat_id: str, message_id: int, category: str) -> None:
        self.db.execute(
            "INSERT OR IGNORE INTO seen_messages(source_chat_id, message_id, category) VALUES (?, ?, ?)",
            (source_chat_id, message_id, category),
        )
        self.db.commit()
