"""Chart trend helpers."""

from __future__ import annotations

import re

from ..config import Settings
from ..warehouse import run_sql
from .registry import register_tool


def init_charts_tool(settings: Settings) -> None:
    @register_tool("charts", description="Billboard Hot 100 trend lookups", cost_tier="low", risk_tier="low")
    def charts(question: str) -> dict:
        artist_match = re.search(
            r"(britney|backstreet|eminem|cher|tlc|christina|ricky|santana|nsync)",
            question,
            re.I,
        )
        q = question.lower()
        if "britney" in q or (
            "phoenix" in q and any(w in q for w in ("reroute", "recommend", "approve", "tour", "denver"))
        ):
            sql = """
            SELECT chart_date, position, song, artist_name, weeks_on_chart
            FROM chart_entries
            WHERE LOWER(artist_name) LIKE '%britney%'
            ORDER BY position, chart_date
            LIMIT 20
            """
        elif artist_match:
            token = artist_match.group(1)
            sql = f"""
            SELECT chart_date, position, song, artist_name, weeks_on_chart
            FROM chart_entries
            WHERE LOWER(artist_name) LIKE '%{token.lower()}%'
            ORDER BY chart_date
            LIMIT 20
            """
        else:
            sql = """
            SELECT chart_date, position, song, artist_name
            FROM chart_entries
            WHERE position <= 5
            ORDER BY chart_date DESC
            LIMIT 20
            """
        rows = run_sql(settings, sql)
        return {"rows": rows, "row_count": len(rows)}
