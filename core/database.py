from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


@dataclass(slots=True)
class StoredPost:
    id: int
    text: str
    media_path: str | None
    scheduled_time: str
    status: str
    telegram_message_id: int | None


class Database:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    media_path TEXT,
                    scheduled_time TEXT NOT NULL,
                    status TEXT NOT NULL,
                    telegram_message_id INTEGER,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS uploads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    processed_at TEXT NOT NULL
                )
                """
            )

    def add_upload(self, filename: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO uploads(filename, processed_at) VALUES(?, ?)",
                (filename, datetime.now(tz=timezone.utc).isoformat()),
            )

    def add_post(self, text: str, media_path: str | None, scheduled_time: datetime, status: str) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO posts(text, media_path, scheduled_time, status, telegram_message_id, created_at)
                VALUES(?, ?, ?, ?, NULL, ?)
                """,
                (text, media_path, scheduled_time.isoformat(), status, datetime.now(tz=timezone.utc).isoformat()),
            )
            return int(cursor.lastrowid)

    def update_post_status(self, post_id: int, status: str, telegram_message_id: int | None = None) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE posts SET status = ?, telegram_message_id = ? WHERE id = ?",
                (status, telegram_message_id, post_id),
            )
