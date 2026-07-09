"""Anomaly detection on show metrics."""

from __future__ import annotations

from ..config import Settings
from ..warehouse import run_sql
from .registry import register_tool


def init_anomaly_tool(settings: Settings) -> None:
    @register_tool(
        "anomaly",
        description="Flag shows with gross < 70% of forecast",
        cost_tier="low",
        risk_tier="medium",
    )
    def anomaly(question: str = "") -> dict:
        sql = """
        SELECT a.name AS artist, v.city, ts.show_date, sm.gross_usd, sm.forecast_usd,
               ROUND(100.0 * sm.gross_usd / NULLIF(sm.forecast_usd, 0), 1) AS pct_of_forecast,
               sm.capacity_pct
        FROM show_metrics sm
        JOIN tour_shows ts ON sm.show_id = ts.show_id
        JOIN artists a ON ts.artist_id = a.artist_id
        JOIN venues v ON ts.venue_id = v.venue_id
        WHERE sm.forecast_usd > 0 AND sm.gross_usd < 0.7 * sm.forecast_usd
        ORDER BY pct_of_forecast
        """
        rows = run_sql(settings, sql)
        return {
            "anomalies": rows,
            "count": len(rows),
            "threshold": "gross < 70% of forecast",
        }
