"""SQLite storage: one row per sector reading, written every simulated minute."""
from __future__ import annotations

import json
import sqlite3
import threading

from shared.events import Event

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sector TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    payload TEXT NOT NULL,
    timestamp TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_readings_sector ON readings (sector, id);
"""


class Store:
    def __init__(self, path: str = ":memory:") -> None:
        # One connection shared across threads, guarded by a lock.
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.executescript(SCHEMA)
        self._lock = threading.Lock()

    def save_event(self, event: Event) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO readings (sector, entity_id, kind, payload, timestamp) "
                "VALUES (?, ?, ?, ?, ?)",
                (event.sector, event.entity_id, event.kind,
                 json.dumps(event.payload), event.timestamp),
            )

    def sector_rows(self, sector: str) -> list[dict]:
        """All payloads for one sector, oldest first."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload FROM readings WHERE sector = ? ORDER BY id", (sector,)
            ).fetchall()
        return [json.loads(row[0]) for row in rows]

    def count(self, sector: str) -> int:
        with self._lock:
            row = self._conn.execute(
                "SELECT COUNT(*) FROM readings WHERE sector = ?", (sector,)
            ).fetchone()
        return int(row[0])