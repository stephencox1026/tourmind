"""Format agent answers for display."""

from __future__ import annotations

from typing import Any


def _money(value: Any) -> str:
    """Currency without '$' — Streamlit KaTeX mangles dollar signs in markdown."""
    try:
        return f"USD {float(value):,.0f}"
    except (TypeError, ValueError):
        return str(value)


def _pct(value: Any) -> str:
    try:
        return f"{float(value):.0f}%"
    except (TypeError, ValueError):
        return str(value)


def _gap_line(gross: Any, forecast: Any) -> str:
    try:
        g, f = float(gross), float(forecast)
        gap = f - g
        miss = 100.0 * (1 - g / f) if f else 0.0
        if gap > 0:
            return (
                f"{_money(g)} actual vs {_money(f)} plan "
                f"({_money(gap)} short, {miss:.0f}% below)"
            )
        return (
            f"{_money(g)} actual vs {_money(f)} plan "
            f"({_money(abs(gap))} ahead)"
        )
    except (TypeError, ValueError, ZeroDivisionError):
        return f"{_money(gross)} actual vs {_money(forecast)} plan"


def _is_region_count_row(row: dict[str, Any]) -> bool:
    return "region" in row and ("show_count" in row or "count" in row)


def _show_line(row: dict[str, Any]) -> str:
    """One human-readable show line for exec summaries."""
    if _is_region_count_row(row):
        region = str(row.get("region") or "?").upper()
        count = row.get("show_count") or row.get("count") or 0
        return f"- {region} region: {count} shows"

    artist = row.get("artist") or row.get("name")
    city = row.get("city")
    if not artist and not city:
        keys = [k for k in row.keys() if k not in ("id",)]
        preview = ", ".join(f"{k}={row.get(k)}" for k in keys[:4])
        return f"- {preview}" if preview else "- (no show detail)"

    artist = artist or "Unknown artist"
    city = city or "unknown market"
    date = row.get("show_date") or ""
    when = f" ({date})" if date else ""
    gross = row.get("gross_usd")
    forecast = row.get("forecast_usd")
    capacity = row.get("capacity_pct")

    head = f"{artist} · {city}{when}"
    bits: list[str] = []
    if gross is not None and forecast is not None:
        bits.append(_gap_line(gross, forecast))
    if capacity is not None:
        bits.append(f"{_pct(capacity)} capacity")
    sold = row.get("sold_out_claim")
    if sold is not None:
        bits.append("press claimed sold out" if int(sold) else "no sold-out claim")
    return f"- {head}: {'; '.join(bits)}" if bits else f"- {head}"


def _revenue_bullets(rows: list[dict[str, Any]], *, limit: int = 6) -> list[str]:
    lines: list[str] = []
    for row in rows[:limit]:
        if _is_region_count_row(row):
            region = str(row.get("region") or "?").upper()
            count = row.get("show_count") or row.get("count") or 0
            lines.append(f"- {region}: **{count}** shows")
            continue
        artist = row.get("artist") or row.get("name")
        city = row.get("city")
        gross = row.get("gross_usd")
        forecast = row.get("forecast_usd")
        if artist and city and gross is not None and forecast is not None:
            lines.append(f"- {artist} · {city}: {_gap_line(gross, forecast)}")
        else:
            lines.append(_show_line(row))
    return lines


def _comparative_insights(rows: list[dict[str, Any]]) -> list[str]:
    """Extra exec bullets that quantify the claim across markets."""
    money = [
        r
        for r in rows
        if r.get("gross_usd") is not None and r.get("forecast_usd") is not None
    ]
    if len(money) < 2:
        return []

    lines: list[str] = []
    by_city: dict[str, list[dict]] = {}
    for r in money:
        city = str(r.get("city") or "unknown").title()
        by_city.setdefault(city, []).append(r)

    if len(by_city) >= 2:
        city_stats: list[tuple[str, float, float, float]] = []
        for city, items in by_city.items():
            gross = sum(float(i["gross_usd"]) for i in items)
            forecast = sum(float(i["forecast_usd"]) for i in items)
            miss = 100.0 * (1 - gross / forecast) if forecast else 0.0
            city_stats.append((city, gross, forecast, miss))
        city_stats.sort(key=lambda t: t[3], reverse=True)
        weak_c, wg, wf, wm = city_stats[0]
        strong_c, sg, sf, sm = city_stats[-1]
        lines.append(
            f"- Market contrast: {weak_c} is {wm:.0f}% below plan "
            f"({_money(wg)} on {_money(wf)} forecast) vs {strong_c} at "
            f"{sm:.0f}% below plan ({_money(sg)} on {_money(sf)} forecast)."
        )

    caps = [
        (r, float(r["capacity_pct"]))
        for r in money
        if r.get("capacity_pct") is not None
    ]
    if len(caps) >= 2:
        caps.sort(key=lambda t: t[1])
        low_r, low_c = caps[0]
        high_r, high_c = caps[-1]
        lines.append(
            f"- Capacity spread: "
            f"{low_r.get('artist') or low_r.get('name')} in "
            f"{low_r.get('city')} at {_pct(low_c)} vs "
            f"{high_r.get('artist') or high_r.get('name')} in "
            f"{high_r.get('city')} at {_pct(high_c)} — "
            "softness is market-specific."
        )

    shortfalls = []
    for r in money:
        try:
            gap = float(r["forecast_usd"]) - float(r["gross_usd"])
            if gap > 0:
                shortfalls.append(gap)
        except (TypeError, ValueError):
            pass
    if shortfalls:
        total_short = sum(shortfalls)
        lines.append(
            f"- Exposure: combined shortfall across these comps is "
            f"{_money(total_short)} vs plan — material enough to justify a routing review."
        )
    return lines


def _supporting_signals(
    chart_rows: list[dict[str, Any]],
    shared_venues: list[dict[str, Any]],
    tool_results: list[dict[str, Any]],
    *,
    sql_rows: list[dict[str, Any]] | None = None,
) -> list[str]:
    """Plain-English supporting points for executives."""
    lines: list[str] = []

    # Billboard — peak + a couple of supporting chart points
    peak_row = None
    for row in chart_rows:
        if row.get("position") in (1, 1.0):
            peak_row = row
            break
    if peak_row:
        lines.append(
            f"- Billboard: {peak_row.get('artist_name')} holds #1 with "
            f"\"{peak_row.get('song')}\" ({peak_row.get('chart_date')}) — "
            "national demand is intact."
        )
        seen_songs = {(peak_row.get("artist_name"), peak_row.get("song"))}
        for r in chart_rows:
            key = (r.get("artist_name"), r.get("song"))
            if r is peak_row or key in seen_songs or r.get("position") is None:
                continue
            seen_songs.add(key)
            lines.append(
                f"- Chart depth: {r.get('artist_name')} — \"{r.get('song')}\" "
                f"at #{r.get('position')} ({r.get('chart_date')})."
            )
            if len(seen_songs) >= 4:
                break
    else:
        chart_bit = format_chart_summary(chart_rows, max_entries=6)
        if chart_bit:
            for line in chart_bit.splitlines():
                if line.startswith("- "):
                    lines.append(f"- Billboard: {line[2:]}")
                elif line.startswith("**"):
                    continue

    # Venue graph — primary + secondary stops
    if shared_venues:
        denver_v = next(
            (v for v in shared_venues if str(v.get("city", "")).lower() == "denver"),
            None,
        )
        ordered = ([denver_v] if denver_v else []) + [
            v for v in shared_venues if v is not denver_v
        ]
        for i, v in enumerate(ordered[:3]):
            artists = ", ".join((v.get("artists") or [])[:4])
            n = len(v.get("artists") or [])
            tail = (
                " — a proven stop on this corridor."
                if i == 0
                else " — additional shared-venue signal for routing."
            )
            lines.append(
                f"- Routing: {v.get('venue')} in {v.get('city')} is shared by "
                f"{artists}"
                + (f" (+{n - 4} more)" if n > 4 else "")
                + tail
            )

    if sql_rows:
        lines.extend(_comparative_insights(sql_rows))

    # Policy / RAG — richer than a one-liner when context exists
    for tr in tool_results:
        if tr.get("tool") == "rag" and tr.get("context"):
            ctx = str(tr.get("context") or "")
            lines.append(
                "- Governance: high-stakes reroutes and cancellations need operator "
                "approval before action."
            )
            if "force majeure" in ctx.lower() or "approval" in ctx.lower():
                lines.append(
                    "- Policy check: tour-ops guidance treats routing changes as "
                    "controlled actions — investigate first, then get sign-off."
                )
            break

    return lines


def _append_citations(lines: list[str], citations: list[dict[str, Any]]) -> list[str]:
    if not citations:
        return lines
    titles = ", ".join(c.get("title", "document") for c in citations[:3])
    lines.append(f"- Source docs: {titles}.")
    return lines


def _region_comparison_summary(
    sql_rows: list[dict[str, Any]],
    chart_rows: list[dict[str, Any]],
    shared_venues: list[dict[str, Any]],
    tool_results: list[dict[str, Any]],
    citations: list[dict[str, Any]] | None = None,
) -> str | None:
    """Exec write-up when SQL returns US/EU (or similar) show counts."""
    region_rows = [r for r in sql_rows if _is_region_count_row(r)]
    if len(region_rows) < 1:
        return None

    counts: dict[str, int] = {}
    for r in region_rows:
        key = str(r.get("region") or "?").upper()
        try:
            counts[key] = int(r.get("show_count") or r.get("count") or 0)
        except (TypeError, ValueError):
            counts[key] = 0

    us = counts.get("US", 0)
    eu = counts.get("EU", 0)
    total = sum(counts.values()) or 1
    us_share = 100.0 * us / total
    eu_share = 100.0 * eu / total

    if us and eu:
        lead = "US" if us >= eu else "EU"
        lag = "EU" if lead == "US" else "US"
        lead_n, lag_n = (us, eu) if lead == "US" else (eu, us)
        ratio = lead_n / lag_n if lag_n else lead_n
        gap = abs(us - eu)
        opener = (
            f"In 1999 the warehouse shows **{us} US** shows vs **{eu} EU** "
            f"({us_share:.0f}% / {eu_share:.0f}%). "
            f"The {lead} book is about **{ratio:.1f}×** the {lag} book "
            f"({gap} more dates) — routing capacity is heavily skewed to the US."
        )
    else:
        bits = ", ".join(f"**{k}**: {v}" for k, v in sorted(counts.items()))
        opener = f"Regional show counts in the warehouse: {bits}."

    sections = [
        opener,
        "\n**Market comps**",
    ]
    for k, v in sorted(counts.items(), key=lambda kv: -kv[1]):
        share = 100.0 * v / total
        sections.append(f"- {k}: **{v}** shows ({share:.0f}% of counted inventory)")
    if us and eu:
        sections.append(
            f"- Imbalance: US holds {us_share:.0f}% of inventory; EU holds "
            f"{eu_share:.0f}% — room to test incremental EU routing if demand supports it."
        )

    sections.append("\n**What the data shows**")
    for k, v in sorted(counts.items(), key=lambda kv: -kv[1]):
        sections.append(f"- {k} region: {v} shows on the books")
    if us and eu and us > eu:
        sections.append(
            f"- Gap size: {us - eu} more US dates than EU in this sample — "
            "any EU expansion should be selective, not a full rebalance."
        )
    signals = _supporting_signals(
        chart_rows, shared_venues, tool_results, sql_rows=sql_rows
    )
    signals = _append_citations(signals, citations or [])
    sections.extend(signals)

    if us > eu * 2 and eu >= 0:
        suggestion = (
            "**Explore adding EU dates where demand and venue availability support it; "
            "US inventory is already dense relative to Europe.**"
        )
    elif eu > us:
        suggestion = (
            "**Review whether US routing is under-booked relative to EU; "
            "rebalance only where comps and capacity justify it.**"
        )
    else:
        suggestion = (
            "**Use the regional split above to prioritize where the next routing "
            "or marketing dollars go.**"
        )

    sections.append("\n### Suggestion based on data")
    sections.append(suggestion)
    return "\n".join(sections)


def build_offline_executive_summary(
    *,
    question: str,
    sql_rows: list[dict[str, Any]],
    reconciliation: dict[str, Any] | None,
    tool_results: list[dict[str, Any]],
    chart_rows: list[dict[str, Any]],
    shared_venues: list[dict[str, Any]],
    citations: list[dict[str, Any]],
    requires_approval: bool = False,
    recommendation: str | None = None,
) -> str:
    """Rule-based long-form exec write-up used when LLMs are offline."""
    q = question.lower()
    reconciliation = reconciliation or {}
    sections: list[str] = []

    # Region aggregates (US vs EU, etc.) — never treat as artist/city show rows
    regional = _region_comparison_summary(
        sql_rows, chart_rows, shared_venues, tool_results, citations
    )
    if regional and (
        any(w in q for w in ("us", "eu", "europe", "region", "compare", "routing"))
        or all(_is_region_count_row(r) for r in sql_rows if r)
    ):
        return regional

    # ── HITL / reroute decisions ──────────────────────────────────────────
    if requires_approval or any(
        w in q for w in ("reroute", "approve", "cancel", "tour leg")
    ):
        if sql_rows and all(_is_region_count_row(r) for r in sql_rows):
            return regional or (
                "Regional counts are available, but show-level comps are not. "
                "Re-run with a market-level question for Phoenix/Denver detail."
            )

        phoenix = [r for r in sql_rows if str(r.get("city", "")).lower() == "phoenix"]
        denver = [r for r in sql_rows if str(r.get("city", "")).lower() == "denver"]
        weak = phoenix or [
            r
            for r in sql_rows
            if r.get("gross_usd") is not None
            and r.get("forecast_usd")
            and float(r["gross_usd"]) < 0.7 * float(r["forecast_usd"])
        ]
        strong = denver or [r for r in sql_rows if r not in weak]
        focus = (weak[:3] + strong[:3])[:6] or [
            r for r in sql_rows[:6] if not _is_region_count_row(r)
        ]

        if weak:
            w = weak[0]
            artist = w.get("artist") or w.get("name") or "the act"
            city = w.get("city") or "the current market"
            cap = w.get("capacity_pct")
            cap_bit = f" at {_pct(cap)} capacity" if cap is not None else ""
            sections.append(
                f"**{artist}** in **{city}** is underperforming{cap_bit} "
                f"({_gap_line(w.get('gross_usd'), w.get('forecast_usd'))}). "
                "This looks like a market problem, not a demand problem for the artist."
            )
        else:
            sections.append(
                "A high-stakes routing change is ready for operator sign-off."
            )

        if focus:
            sections.append("\n**Market comps**")
            sections.extend(_revenue_bullets(focus, limit=6))

        sections.append("\n**What the data shows**")
        for row in focus:
            sections.append(_show_line(row))
        signals = _supporting_signals(
            chart_rows, shared_venues, tool_results, sql_rows=focus
        )
        signals = _append_citations(signals, citations)
        sections.extend(signals)

        sections.append("\n### Suggestion based on data")
        rec = recommendation or (
            "Reroute the underperforming Southwest leg from Phoenix to Denver."
        )
        sections.append(f"**{rec.rstrip('.')}.**")
        return "\n".join(sections)

    # ── Sold-out / reconciliation ─────────────────────────────────────────
    if reconciliation.get("mismatches") or reconciliation.get("summary"):
        sections.append(
            reconciliation.get("summary")
            or "Warehouse metrics and press claims do not fully agree."
        )
        money_rows = [
            r
            for r in sql_rows
            if r.get("gross_usd") is not None or r.get("forecast_usd") is not None
        ]
        show_rows = [r for r in (sql_rows or money_rows) if not _is_region_count_row(r)]
        if money_rows:
            sections.append("\n**Market comps**")
            sections.extend(_revenue_bullets(money_rows, limit=6))
        sections.append("\n**What the data shows**")
        for row in show_rows[:6]:
            sections.append(_show_line(row))
        for row in show_rows[:6]:
            cap = row.get("capacity_pct")
            sold = row.get("sold_out_claim")
            if cap is not None and sold is not None:
                claim = "sold out" if int(sold) else "not sold out"
                sections.append(
                    f"- Claim vs floor: press says {claim}, warehouse shows "
                    f"{_pct(cap)} capacity for {row.get('artist') or row.get('name')} "
                    f"in {row.get('city')}."
                )
                break
        signals = _supporting_signals(
            chart_rows, shared_venues, tool_results, sql_rows=show_rows
        )
        signals = _append_citations(signals, citations)
        sections.extend(signals)
        sections.append(
            "- Reconciliation: press sold-out language does not match warehouse "
            "attendance or capacity — treat as marketing until metrics confirm."
        )
        sections.append("\n### Suggestion based on data")
        sections.append(
            "**Treat the sold-out claim as marketing language until attendance and capacity "
            "confirm it.**"
        )
        return "\n".join(sections)

    # ── Anomaly / underperformance / general warehouse scan ───────────────
    anomaly_rows: list[dict] = []
    anomaly_count = None
    for tr in tool_results:
        if tr.get("tool") == "anomaly":
            anomaly_rows = tr.get("anomalies") or tr.get("rows") or []
            anomaly_count = tr.get("count")
    rows = [
        r
        for r in (anomaly_rows or sql_rows)
        if not _is_region_count_row(r)
    ]
    if not rows and regional:
        return regional
    if rows:
        weak = [
            r
            for r in rows
            if r.get("gross_usd") is not None
            and r.get("forecast_usd")
            and float(r["gross_usd"]) < 0.7 * float(r["forecast_usd"])
        ]
        strong = [r for r in rows if r not in weak]
        focus = (weak[:4] + strong[:2])[:6] or rows[:6]

        if anomaly_count:
            sections.append(
                f"**{anomaly_count} shows** are below 70% of forecast. "
                "Softness is concentrated in specific markets — not across the full tour."
            )
        elif weak:
            w = weak[0]
            artist = w.get("artist") or w.get("name") or "the act"
            city = w.get("city") or "a key market"
            cap = w.get("capacity_pct")
            cap_bit = f" at {_pct(cap)} capacity" if cap is not None else ""
            sections.append(
                f"**{artist}** in **{city}** is underperforming{cap_bit} "
                f"({_gap_line(w.get('gross_usd'), w.get('forecast_usd'))}). "
                "Compare weak vs strong markets before changing routing or spend."
            )
        else:
            sections.append(
                "Tour warehouse results for this alert, with market comps and supporting signals."
            )

        sections.append("\n**Market comps**")
        sections.extend(_revenue_bullets(focus, limit=6))

        sections.append("\n**What the data shows**")
        for row in focus:
            sections.append(_show_line(row))
        signals = _supporting_signals(
            chart_rows, shared_venues, tool_results, sql_rows=focus
        )
        signals = _append_citations(signals, citations)
        sections.extend(signals)

        sections.append("\n### Suggestion based on data")
        if weak:
            sections.append(
                "**Prioritize markets furthest below forecast; consider routing or marketing changes.**"
            )
        else:
            sections.append(
                "**Use the comps and evidence above for the ops decision on this alert.**"
            )
        return "\n".join(sections)

    if regional:
        return regional

    # ── Charts / graph only ───────────────────────────────────────────────
    chart_bit = format_chart_summary(chart_rows, max_entries=6)
    graph_bit = format_graph_summary(shared_venues, max_venues=5)
    if chart_bit or graph_bit:
        parts = [
            "Supporting market signals for this investigation:",
            "\n**What the data shows**",
        ]
        signals = _supporting_signals(
            chart_rows, shared_venues, tool_results, sql_rows=sql_rows
        )
        signals = _append_citations(signals, citations)
        if signals:
            parts.extend(signals)
        else:
            if chart_bit:
                parts.append(f"- {chart_bit}")
            if graph_bit:
                parts.append(f"- {graph_bit}")
        parts.append("\n### Suggestion based on data")
        parts.append("**Use the market signals above to guide the next ops move.**")
        return "\n".join(parts)

    if citations:
        titles = ", ".join(c.get("title", "document") for c in citations[:3])
        return (
            f"Relevant tour-ops guidance is in: {titles}.\n\n"
            "**What the data shows**\n"
            f"- Cited policy / docs: {titles}\n"
            "- These documents set the approval bar for routing and spend changes.\n\n"
            "### Suggestion based on data\n"
            "**Follow the cited policy before changing routing or spend.**"
        )

    return (
        "I could not find enough tour data or documents to answer that question "
        "with an executive summary."
    )


def format_chart_summary(rows: list[dict[str, Any]], *, max_entries: int = 4) -> str:
    """Build a Billboard chart paragraph from chart_entries rows."""
    if not rows:
        return ""

    best_by_artist: dict[str, dict] = {}
    for row in rows:
        artist = row.get("artist_name") or "Unknown artist"
        pos = row.get("position")
        if pos is None:
            continue
        current = best_by_artist.get(artist)
        if current is None or pos < current.get("position", 999):
            best_by_artist[artist] = row

    lines: list[str] = []
    for artist, row in list(best_by_artist.items())[:3]:
        song = row.get("song") or "Unknown"
        pos = row.get("position")
        date = row.get("chart_date") or ""
        lines.append(f"- {artist} — \"{song}\" peaked at #{pos} ({date})")

    extras = []
    for row in rows[:max_entries]:
        if row.get("artist_name") in best_by_artist and row is best_by_artist.get(
            row.get("artist_name")
        ):
            continue
        extras.append(
            f"- {row.get('chart_date')}: #{row.get('position')} "
            f"{row.get('artist_name')} — {row.get('song')}"
        )
        if len(extras) >= 2:
            break

    body = "\n".join(lines + extras)
    return f"**Billboard chart context:**\n{body}" if body else ""


def format_graph_summary(shared_venues: list[dict[str, Any]], *, max_venues: int = 4) -> str:
    if not shared_venues:
        return ""
    lines: list[str] = []
    for v in shared_venues[:max_venues]:
        artists = ", ".join((v.get("artists") or [])[:4])
        lines.append(f"- {v.get('venue')} ({v.get('city')}): {artists}")
    return (
        "**Venue graph context:** Artists share these venues "
        "(similar routing / fan-base signal):\n" + "\n".join(lines)
    )


def ensure_chart_in_answer(answer: str, chart_summary: str) -> str:
    """Append chart block if data exists but answer omits chart context."""
    if not chart_summary.strip():
        return answer
    lower = answer.lower()
    if any(
        token in lower
        for token in ("billboard", "hot 100", "chart context", "#1", "peaked at #")
    ):
        return answer
    return _insert_before_suggestion(answer, chart_summary)


def ensure_graph_in_answer(answer: str, graph_summary: str) -> str:
    """Append venue-graph block if data exists but answer omits it."""
    if not graph_summary.strip():
        return answer
    lower = answer.lower()
    if any(
        token in lower
        for token in (
            "venue graph",
            "shared venue",
            "graph analysis",
            "graph:",
            "ball arena",
            "routing:",
        )
    ):
        return answer
    return _insert_before_suggestion(answer, graph_summary)


def _insert_before_suggestion(answer: str, block: str) -> str:
    """Keep Suggestion based on data as the final section."""
    marker = "### Suggestion based on data"
    if marker in answer:
        body, _, rest = answer.partition(marker)
        return f"{body.rstrip()}\n\n{block.strip()}\n\n{marker}{rest}"
    if answer.strip():
        return f"{answer.strip()}\n\n{block}"
    return block
