"""Database helpers for SQLite and Postgres."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from .config import Settings


@contextmanager
def connect(settings: Settings) -> Iterator[Any]:
    if settings.uses_postgres:
        import psycopg

        with psycopg.connect(settings.database_url) as conn:
            yield conn
    else:
        import sqlite3

        conn = sqlite3.connect(settings.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()


def warehouse_ready(settings: Settings) -> bool:
    try:
        with connect(settings) as conn:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM artists")
            row = cur.fetchone()
            count = row[0] if row else 0
            return count > 0
    except Exception:
        return False


def index_ready(settings: Settings) -> bool:
    return (settings.index_dir / "chunks.json").exists()
