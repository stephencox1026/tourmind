"""Answer formatting tests."""

from __future__ import annotations

from app.answer_format import ensure_chart_in_answer, format_chart_summary


def test_format_chart_summary():
    rows = [
        {
            "artist_name": "Britney Spears",
            "song": "...Baby One More Time",
            "position": 1,
            "chart_date": "1999-01-16",
            "weeks_on_chart": 4,
        }
    ]
    text = format_chart_summary(rows)
    assert "Billboard chart context" in text
    assert "Britney Spears" in text
    assert "#1" in text


def test_ensure_chart_appended():
    answer = "Rerouting to Denver is feasible based on venue data."
    chart = "**Billboard chart context:** Britney Spears peaked at #1."
    merged = ensure_chart_in_answer(answer, chart)
    assert "Billboard chart context" in merged
    assert "Rerouting" in merged
