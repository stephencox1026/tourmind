"""SQL schema context and text-to-SQL tool."""

from __future__ import annotations

import re

from ..config import Settings
from ..warehouse import run_sql
from .registry import register_tool

SCHEMA_CONTEXT = """
Tables:
- artists(artist_id, name, genre, country, debut_year)
- releases(release_id, artist_id, title, label, release_date)
- chart_entries(entry_id, chart_date, position, song, artist_name, artist_id, weeks_on_chart)
- venues(venue_id, name, city, country, capacity)
- tour_shows(show_id, artist_id, venue_id, show_date, tour_name)
- show_metrics(show_id, attendance, gross_usd, forecast_usd, capacity_pct, sold_out_claim)

Joins:
- tour_shows.artist_id = artists.artist_id
- tour_shows.venue_id = venues.venue_id
- show_metrics.show_id = tour_shows.show_id
- chart_entries.artist_id = artists.artist_id

Notes:
- Phoenix venue: America West Arena (city='Phoenix')
- Underperforming: gross_usd < 0.7 * forecast_usd
- Sold out verification: capacity_pct >= 95
"""

SQL_TEMPLATES: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"phoenix.*britney|britney.*phoenix", re.I),
        """
        SELECT a.name AS artist, v.city, ts.show_date, sm.gross_usd, sm.forecast_usd,
               sm.capacity_pct, sm.sold_out_claim
        FROM tour_shows ts
        JOIN artists a ON ts.artist_id = a.artist_id
        JOIN venues v ON ts.venue_id = v.venue_id
        JOIN show_metrics sm ON sm.show_id = ts.show_id
        WHERE a.name LIKE '%Britney%' AND v.city = 'Phoenix'
        ORDER BY ts.show_date
        """.strip(),
    ),
    (
        re.compile(r"backstreet.*phoenix|phoenix.*backstreet|sold.?out.*backstreet", re.I),
        """
        SELECT a.name AS artist, v.name AS venue, v.city, sm.attendance, v.capacity,
               sm.capacity_pct, sm.sold_out_claim, sm.gross_usd
        FROM tour_shows ts
        JOIN artists a ON ts.artist_id = a.artist_id
        JOIN venues v ON ts.venue_id = v.venue_id
        JOIN show_metrics sm ON sm.show_id = ts.show_id
        WHERE a.name LIKE '%Backstreet%' AND v.city = 'Phoenix'
        """.strip(),
    ),
    (
        re.compile(r"underperform|below forecast|gross.*forecast|70%", re.I),
        """
        SELECT a.name AS artist, v.city, ts.show_date, sm.gross_usd, sm.forecast_usd,
               ROUND(100.0 * sm.gross_usd / sm.forecast_usd, 1) AS pct_of_forecast
        FROM show_metrics sm
        JOIN tour_shows ts ON sm.show_id = ts.show_id
        JOIN artists a ON ts.artist_id = a.artist_id
        JOIN venues v ON ts.venue_id = v.venue_id
        WHERE sm.gross_usd < 0.7 * sm.forecast_usd
        ORDER BY pct_of_forecast
        """.strip(),
    ),
    (
        re.compile(r"compare.*us.*eu|us vs eu|europe.*united states", re.I),
        """
        SELECT
          CASE WHEN v.country = 'US' THEN 'US' ELSE 'EU' END AS region,
          COUNT(*) AS show_count
        FROM tour_shows ts
        JOIN venues v ON ts.venue_id = v.venue_id
        JOIN artists a ON ts.artist_id = a.artist_id
        WHERE ts.show_date LIKE '1999%'
        GROUP BY region
        """.strip(),
    ),
    (
        re.compile(r"peak.*hot.?100|#1|number one", re.I),
        """
        SELECT artist_name, song, chart_date, position
        FROM chart_entries
        WHERE position = 1
        ORDER BY chart_date DESC
        LIMIT 15
        """.strip(),
    ),
    (
        re.compile(r"reroute|recommend.*phoenix|phoenix.*denver|cancel.*leg", re.I),
        """
        SELECT a.name AS artist, v.city, ts.show_date, sm.gross_usd, sm.forecast_usd, sm.capacity_pct
        FROM tour_shows ts
        JOIN artists a ON ts.artist_id = a.artist_id
        JOIN venues v ON ts.venue_id = v.venue_id
        JOIN show_metrics sm ON sm.show_id = ts.show_id
        WHERE v.city IN ('Phoenix', 'Denver')
        ORDER BY ts.show_date
        """.strip(),
    ),
    (
        re.compile(r"eminem.*phoenix|phoenix.*eminem", re.I),
        """
        SELECT a.name, v.city, ts.show_date, sm.gross_usd, sm.forecast_usd, sm.capacity_pct
        FROM tour_shows ts
        JOIN artists a ON ts.artist_id = a.artist_id
        JOIN venues v ON ts.venue_id = v.venue_id
        JOIN show_metrics sm ON sm.show_id = ts.show_id
        WHERE a.name LIKE '%Eminem%' AND v.city = 'Phoenix'
        """.strip(),
    ),
]


def resolve_sql(question: str, settings: Settings) -> tuple[str | None, list[dict]]:
    q = question.strip()
    for pattern, sql in SQL_TEMPLATES:
        if pattern.search(q):
            try:
                rows = run_sql(settings, sql)
                return sql, rows
            except Exception:
                continue
    return None, []


def init_sql_tool(settings: Settings) -> None:
    @register_tool("sql", description="Query touring warehouse (read-only SQL)", cost_tier="medium", risk_tier="low")
    def sql(question: str) -> dict:
        sql_text, rows = resolve_sql(question, settings)
        if not sql_text:
            return {"ok": False, "error": "No matching SQL template", "rows": []}
        return {"sql": sql_text, "rows": rows, "row_count": len(rows)}
