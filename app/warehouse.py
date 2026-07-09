"""Music touring warehouse schema and seeding."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from .config import Settings
from .db import connect

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS artists (
    artist_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    genre TEXT,
    country TEXT,
    debut_year INTEGER
);

CREATE TABLE IF NOT EXISTS releases (
    release_id TEXT PRIMARY KEY,
    artist_id TEXT NOT NULL,
    title TEXT NOT NULL,
    label TEXT,
    release_date TEXT,
    FOREIGN KEY (artist_id) REFERENCES artists(artist_id)
);

CREATE TABLE IF NOT EXISTS chart_entries (
    entry_id INTEGER PRIMARY KEY,
    chart_date TEXT NOT NULL,
    position INTEGER NOT NULL,
    song TEXT NOT NULL,
    artist_name TEXT NOT NULL,
    artist_id TEXT,
    weeks_on_chart INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS venues (
    venue_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT,
    country TEXT,
    capacity INTEGER
);

CREATE TABLE IF NOT EXISTS tour_shows (
    show_id TEXT PRIMARY KEY,
    artist_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    show_date TEXT NOT NULL,
    tour_name TEXT,
    setlist_url TEXT,
    FOREIGN KEY (artist_id) REFERENCES artists(artist_id),
    FOREIGN KEY (venue_id) REFERENCES venues(venue_id)
);

CREATE TABLE IF NOT EXISTS show_metrics (
    show_id TEXT PRIMARY KEY,
    attendance INTEGER,
    gross_usd REAL,
    forecast_usd REAL,
    capacity_pct REAL,
    sold_out_claim INTEGER DEFAULT 0,
    FOREIGN KEY (show_id) REFERENCES tour_shows(show_id)
);

CREATE TABLE IF NOT EXISTS agent_runs (
    run_id TEXT PRIMARY KEY,
    question TEXT,
    variant TEXT,
    answer TEXT,
    trace_json TEXT,
    latency_ms REAL,
    cost_usd REAL,
    faithfulness REAL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS guardrail_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT,
    kind TEXT,
    reason TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def init_schema(settings: Settings) -> None:
    with connect(settings) as conn:
        for stmt in SCHEMA_SQL.split(";"):
            s = stmt.strip()
            if s:
                conn.execute(s)
        conn.commit()


def _load_csv(cache_dir: Path, name: str) -> pd.DataFrame:
    path = cache_dir / name
    if not path.exists():
        raise FileNotFoundError(f"Missing cache file: {path}")
    return pd.read_csv(path)


def seed_from_cache(settings: Settings) -> dict[str, int]:
    settings.ensure_dirs()
    init_schema(settings)
    cache = settings.cache_dir
    counts: dict[str, int] = {}

    tables = {
        "artists": _load_csv(cache, "artists.csv"),
        "releases": _load_csv(cache, "releases.csv"),
        "chart_entries": _load_csv(cache, "chart_entries.csv"),
        "venues": _load_csv(cache, "venues.csv"),
        "tour_shows": _load_csv(cache, "tour_shows.csv"),
        "show_metrics": _load_csv(cache, "show_metrics.csv"),
    }

    with connect(settings) as conn:
        for table, df in tables.items():
            conn.execute(f"DELETE FROM {table}")
            cols = ", ".join(df.columns)
            placeholders = ", ".join(["?"] * len(df.columns))
            for row in df.itertuples(index=False):
                conn.execute(
                    f"INSERT INTO {table} ({cols}) VALUES ({placeholders})",
                    tuple(row),
                )
            counts[table] = len(df)
        conn.commit()

    return counts


def run_sql(settings: Settings, sql: str, *, max_rows: int = 50) -> list[dict[str, Any]]:
    sql_clean = sql.strip().rstrip(";")
    lowered = sql_clean.lower()
    if not lowered.startswith("select"):
        raise ValueError("Only SELECT queries are allowed")
    forbidden = ("insert", "update", "delete", "drop", "alter", "create", "attach", "pragma")
    for word in forbidden:
        if word in lowered:
            raise ValueError(f"Forbidden keyword: {word}")

    with connect(settings) as conn:
        cur = conn.cursor()
        cur.execute(sql_clean)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchmany(max_rows)
        return [dict(zip(cols, row)) for row in rows]


def table_counts(settings: Settings) -> dict[str, int]:
    tables = ["artists", "releases", "chart_entries", "venues", "tour_shows", "show_metrics"]
    out: dict[str, int] = {}
    with connect(settings) as conn:
        for t in tables:
            try:
                cur = conn.cursor()
                cur.execute(f"SELECT COUNT(*) FROM {t}")
                row = cur.fetchone()
                out[t] = int(row[0]) if row else 0
            except Exception:
                out[t] = 0
    return out


def save_agent_run(
    settings: Settings,
    *,
    run_id: str,
    question: str,
    variant: str,
    answer: str,
    trace: list[dict],
    latency_ms: float,
    cost_usd: float = 0.0,
    faithfulness: float | None = None,
) -> None:
    with connect(settings) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO agent_runs
            (run_id, question, variant, answer, trace_json, latency_ms, cost_usd, faithfulness)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                question,
                variant,
                answer,
                json.dumps(trace),
                latency_ms,
                cost_usd,
                faithfulness,
            ),
        )
        conn.commit()


def recent_runs(settings: Settings, limit: int = 20) -> list[dict[str, Any]]:
    with connect(settings) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT run_id, question, variant, latency_ms, cost_usd, faithfulness, created_at
            FROM agent_runs ORDER BY created_at DESC LIMIT ?
            """,
            (limit,),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
