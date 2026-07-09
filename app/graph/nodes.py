"""LangGraph node implementations."""

from __future__ import annotations

import re
import time
from typing import Any

from ..answer_format import (
    build_offline_executive_summary,
    ensure_chart_in_answer,
    ensure_graph_in_answer,
    format_chart_summary,
    format_graph_summary,
)
from ..config import Settings
from ..guardrails.validators import validate_output
from ..llm import get_llm
from ..tools.registry import run_tool
from .planner import new_approval_id, plan_question


def _trace(step: str, node: str, ms: float, detail: str = "") -> dict:
    return {"step": step, "node": node, "latency_ms": round(ms, 1), "detail": detail}


def planner_node(settings: Settings, state: dict) -> dict:
    t0 = time.perf_counter()
    question = state["question"]
    tools, requires_approval, recommendation = plan_question(settings, question)
    ms = (time.perf_counter() - t0) * 1000
    return {
        "plan": tools,
        "requires_approval": requires_approval,
        "recommendation": recommendation,
        "approval_id": new_approval_id() if requires_approval else None,
        "approval_status": "pending" if requires_approval else None,
        "trace": [_trace("plan", "planner", ms, detail=", ".join(tools))],
    }


def _run_planned_tools(settings: Settings, state: dict) -> dict:
    question = state["question"]
    plan = state.get("plan") or []
    tool_results: list[dict] = []
    trace: list[dict] = []
    citations: list[dict] = []
    sql: str | None = None
    sql_rows: list[dict] = []
    chart_rows: list[dict] = []
    shared_venues: list[dict] = []

    for tool_name in plan:
        t0 = time.perf_counter()
        if tool_name == "reconcile":
            continue
        result = run_tool(tool_name, question=question)
        ms = (time.perf_counter() - t0) * 1000
        tool_results.append(result)
        trace.append(
            _trace(
                f"tool:{tool_name}",
                tool_name,
                ms,
                detail=f"ok={result.get('ok', True)}",
            )
        )
        if tool_name == "rag" and result.get("citations"):
            citations.extend(result["citations"])
        if tool_name == "sql" and result.get("sql"):
            sql = result["sql"]
            sql_rows = result.get("rows") or []
        if tool_name == "charts" and result.get("rows"):
            chart_rows = result.get("rows") or []
        if tool_name == "graph" and result.get("shared_venues"):
            shared_venues = result.get("shared_venues") or []

    return {
        "tool_results": tool_results,
        "trace": trace,
        "citations": citations,
        "sql": sql,
        "sql_rows": sql_rows,
        "chart_rows": chart_rows,
        "shared_venues": shared_venues,
    }


def research_data_node(settings: Settings, state: dict) -> dict:
    return _run_planned_tools(settings, state)


def parallel_research_data_node(settings: Settings, state: dict) -> dict:
    # v2 graph uses same execution; parallel is logical in plan ordering
    return _run_planned_tools(settings, state)


def reconcile_node(settings: Settings, state: dict) -> dict:
    t0 = time.perf_counter()
    question = state["question"].lower()
    sql_rows = state.get("sql_rows") or []
    citations = state.get("citations") or []

    doc_sold_out = any(
        "sold out" in (c.get("title", "") + " " + c.get("source", "")).lower()
        or "sold out" in question
        for c in citations
    ) or "sold out" in question

    mismatches: list[str] = []
    checks: list[str] = []

    for row in sql_rows:
        cap = row.get("capacity_pct")
        sold_claim = row.get("sold_out_claim")
        artist = row.get("artist") or row.get("name") or "artist"
        city = row.get("city") or ""
        if cap is not None:
            if doc_sold_out and float(cap) < 95:
                mismatches.append(
                    f"{artist} {city}: press/doc claims sold out but capacity was {cap}%"
                )
            elif sold_claim and float(cap) < 95:
                mismatches.append(
                    f"{artist} {city}: sold_out_claim=1 but capacity was only {cap}%"
                )
            else:
                checks.append(f"{artist} {city}: sold-out claim consistent ({cap}% capacity)")

    reconciliation = {
        "mismatches": mismatches,
        "checks": checks,
        "status": "mismatch" if mismatches else "ok",
        "summary": (
            "; ".join(mismatches)
            if mismatches
            else ("; ".join(checks) if checks else "No reconciliation targets found.")
        ),
    }
    ms = (time.perf_counter() - t0) * 1000
    return {
        "reconciliation": reconciliation,
        "trace": [_trace("reconcile", "reconcile", ms, detail=reconciliation["status"])],
    }


def analyst_node(settings: Settings, state: dict) -> dict:
    t0 = time.perf_counter()
    question = state["question"]
    sql_rows = state.get("sql_rows") or []
    citations = state.get("citations") or []
    reconciliation = state.get("reconciliation") or {}
    tool_results = state.get("tool_results") or []
    chart_rows = state.get("chart_rows") or []
    shared_venues = state.get("shared_venues") or []
    for tr in tool_results:
        if tr.get("tool") == "charts" and tr.get("rows"):
            chart_rows = tr.get("rows") or chart_rows
        if tr.get("tool") == "graph" and tr.get("shared_venues"):
            shared_venues = tr.get("shared_venues") or shared_venues

    chart_summary = format_chart_summary(chart_rows)
    graph_summary = format_graph_summary(shared_venues)

    if settings.is_offline:
        answer = build_offline_executive_summary(
            question=question,
            sql_rows=sql_rows,
            reconciliation=reconciliation,
            tool_results=tool_results,
            chart_rows=chart_rows,
            shared_venues=shared_venues,
            citations=citations,
            requires_approval=bool(state.get("requires_approval")),
            recommendation=state.get("recommendation"),
        )
        answer = ensure_chart_in_answer(answer, chart_summary)
        answer = ensure_graph_in_answer(answer, graph_summary)
    else:
        llm = get_llm(settings, role="analyst")
        context = {
            "sql_rows": sql_rows[:10],
            "chart_rows": chart_rows[:10],
            "shared_venues": shared_venues[:10],
            "citations": citations,
            "reconciliation": reconciliation,
            "tool_results": [
                {k: v for k, v in tr.items() if k != "context"} for tr in tool_results
            ],
        }
        system = (
            "You are a tour operations analyst writing for an ops executive. "
            "Structure the answer as: **Situation** (what is happening in plain English), "
            "**Evidence** (2-5 bullet points with $ and % figures — never raw field names "
            "like gross_usd), and end with **Suggestion based on data** as the focal "
            "recommendation (the action to approve, reject, or take next). Use ONLY "
            "provided data. Cite docs with [n] when used. "
            "When chart_rows exist, include Billboard Hot 100 song/position/date. "
            "When shared_venues exist, name venues and artists. "
            "Never dump key=value SQL rows."
        )
        answer = llm.complete(system, f"Question: {question}\n\nData:\n{context}")
        answer = ensure_chart_in_answer(answer, chart_summary)
        answer = ensure_graph_in_answer(answer, graph_summary)

    ms = (time.perf_counter() - t0) * 1000
    return {
        "draft_answer": answer,
        "answer": answer,
        "chart_rows": chart_rows,
        "shared_venues": shared_venues,
        "trace": [_trace("analyze", "analyst", ms)],
    }


def critic_node(settings: Settings, state: dict) -> dict:
    t0 = time.perf_counter()
    answer = state.get("draft_answer") or state.get("answer") or ""
    sql_rows = state.get("sql_rows") or []
    citations = state.get("citations") or []
    tool_results = state.get("tool_results") or []
    has_numeric = bool(re.search(r"\d", answer))
    has_data_rows = bool(sql_rows) or any(
        tr.get("rows") or tr.get("anomalies") for tr in tool_results
    )
    has_doc_context = bool(citations) or any(tr.get("tool") == "rag" and tr.get("context") for tr in tool_results)
    numeric_from_data = has_numeric and (has_data_rows or has_doc_context)

    result = validate_output(
        answer,
        citations=citations,
        sql_ok=has_data_rows or has_doc_context or not has_numeric,
        has_numeric_claim=has_numeric,
        numeric_from_sql=numeric_from_data,
    )
    ms = (time.perf_counter() - t0) * 1000
    out: dict[str, Any] = {
        "trace": [_trace("critic", "critic", ms, detail="pass" if result.allowed else result.reason)],
    }
    if not result.allowed:
        out["guardrail_block"] = result.reason
        out["answer"] = (
            "I found relevant data but cannot state a confident answer that passes "
            f"output guardrails ({result.reason}). See trace and sources."
        )
    else:
        out["answer"] = answer
    return out


def hitl_gate_node(settings: Settings, state: dict) -> dict:
    if not state.get("requires_approval"):
        return {}
    return {
        "approval_status": state.get("approval_status") or "pending",
        "trace": [
            _trace(
                "hitl",
                "hitl_gate",
                0,
                detail=state.get("approval_status") or "pending",
            )
        ],
    }
