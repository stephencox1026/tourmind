"""TourMind Agent Command Center — primary UI (NOT a chatbot)."""

from __future__ import annotations

import os
import sys
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import streamlit as st

# Fast, reliable demos without waiting on Ollama (override with TOURMIND_OFFLINE=false).
os.environ.setdefault("TOURMIND_OFFLINE", "true")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.agent import TourMindAgent  # noqa: E402
from app.answer_format import build_offline_executive_summary  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db import index_ready, warehouse_ready  # noqa: E402
from app.investigations import (  # noqa: E402
    Investigation,
    load_demo_investigations,
    priority_color,
    status_label,
)
from app.warehouse import table_counts  # noqa: E402

# Ensure settings pick up TOURMIND_OFFLINE set above (lru_cache may be warm).
get_settings.cache_clear()
settings = get_settings()
ready = warehouse_ready(settings) and index_ready(settings)

st.set_page_config(
    page_title="TourMind Agent Command Center",
    page_icon="🎛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar (top): what this is and how to use it ───────────────────────────
with st.sidebar:
    st.markdown(
        '<div class="sidebar-brand">TourMind Agent Command Center</div>',
        unsafe_allow_html=True,
    )
    st.markdown("**What this is:**")
    st.markdown(
        "TourMind is a multi-agent command center for live-music touring — not a "
        "single chatbot. A planner dispatches specialist agents (SQL warehouse, "
        "document search, Billboard charts, venue graphs, anomaly scans). An "
        "analyst turns their findings into an exec brief; a critic checks the "
        "answer; then a human approves or rejects before anything ships."
    )
    st.markdown("**How to use it:**")
    st.markdown(
        """
1. Approvals — open a message, review the agents' evidence, Approve or Reject.
2. Investigations — pick an alert, open Details to see the agent evidence, then To Inbox for approval.
3. Switch back to Approvals to see the new inbox item.
        """
    )
    st.markdown("**Why it matters in a corporate setting:**")
    st.markdown(
        "Most companies already have the data — the hard part is turning alerts "
        "into decisions quickly without unchecked risk. A coordinated agent team "
        "(data, documents, charts, anomalies, analyst, critic) investigates in "
        "parallel and stops for human sign-off, which means faster exception "
        "handling, fewer costly mistakes, and a clear approval trail. The same "
        "pattern fits fraud review, escalations, supply-chain disruptions, and "
        "finance exceptions — anywhere speed matters but blind automation does not."
    )
    if ready:
        counts = table_counts(settings)
        st.caption(
            f"Data loaded: {counts.get('artists', 0)} artists · "
            f"{counts.get('tour_shows', 0)} shows · "
            f"{counts.get('chart_entries', 0)} chart entries"
        )
    else:
        st.caption("Run `make demo` to load tour data.")

st.markdown(
    """
    <style>
    :root {
        --tm-sidebar: #0F1419;
        --tm-main: #1A2332;
        --tm-panel: #212C3D;
        --tm-border: #2A3648;
        --tm-divider: #243041;
    }
    /* Main / right: muted slate */
    .stApp,
    [data-testid="stAppViewContainer"],
    .stAppHeader,
    header[data-testid="stHeader"],
    [data-testid="stHeader"],
    .main,
    .main .block-container,
    section.main,
    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"] {
        background-color: var(--tm-main) !important;
        background: var(--tm-main) !important;
    }
    /* Left: graphite */
    section[data-testid="stSidebar"],
    section[data-testid="stSidebar"] > div,
    [data-testid="stSidebarContent"],
    [data-testid="stSidebarUserContent"] {
        background-color: var(--tm-sidebar) !important;
        background: var(--tm-sidebar) !important;
    }
    section[data-testid="stSidebar"] {
        border-right: 1px solid var(--tm-divider) !important;
        box-shadow: none !important;
    }
    .inv-card { border:1px solid var(--tm-border); border-radius:8px; padding:0.75rem; margin-bottom:0.5rem; background: transparent; color: #f5f5f5 !important; }
    .inv-card strong { color: #f5f5f5 !important; font-weight: 600; }
    .inv-card small { color: #c8cdd4 !important; opacity: 1 !important; }
    .inv-selected { border-color:#3b82f6; background: rgba(33, 44, 61, 0.85); }
    .priority-dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:6px; }
    .kpi-row {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 0.75rem;
        margin: 0;
        width: 100%;
    }
    .kpi-tile {
        background: var(--tm-panel);
        border: 1px solid var(--tm-border);
        border-radius: 10px;
        padding: 1rem 0.75rem;
        text-align: center;
    }
    .kpi-label {
        color: #a3a3a3;
        font-size: 0.8rem;
        margin-bottom: 0.35rem;
        letter-spacing: 0.02em;
    }
    .kpi-value {
        color: #f5f5f5;
        font-size: 1.45rem;
        font-weight: 700;
        line-height: 1.2;
    }
    /* Stacked panels */
    .st-key-panel_inbox,
    .st-key-panel_evidence_appr,
    .st-key-panel_decision_log,
    .st-key-panel_queue,
    .st-key-panel_evidence_inv,
    div[class*="st-key-panel_"] {
        background-color: var(--tm-panel) !important;
        background: var(--tm-panel) !important;
        border: 1px solid var(--tm-border) !important;
        border-radius: 10px !important;
    }
    div[class*="st-key-panel_"] > div,
    div[class*="st-key-panel_"] [data-testid="stVerticalBlock"],
    div[class*="st-key-panel_"] [data-testid="stVerticalBlockBorderWrapper"],
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: var(--tm-panel) !important;
        background: var(--tm-panel) !important;
    }
    /* Keep markdown / HTML cards readable on dark panels */
    div[class*="st-key-panel_"] p,
    div[class*="st-key-panel_"] span,
    div[class*="st-key-panel_"] li,
    div[class*="st-key-panel_"] strong,
    div[class*="st-key-panel_"] [data-testid="stMarkdownContainer"],
    div[class*="st-key-panel_"] [data-testid="stMarkdownContainer"] * {
        color: #e8eaed !important;
    }
    div[class*="st-key-panel_"] small {
        color: #c8cdd4 !important;
    }
    /* Investigations: fixed equal-height panels; allow scroll inside */
    .st-key-panel_queue,
    .st-key-panel_evidence_inv,
    div[class*="st-key-panel_queue"],
    div[class*="st-key-panel_evidence_inv"] {
        overflow: auto !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border: 1px solid var(--tm-border) !important;
        border-radius: 10px !important;
    }
    .panel-gap { height: 1rem; }
    /* Light-grey buttons — contrast on dark panels */
    div.stButton > button,
    button[kind="secondary"],
    button[kind="primary"],
    button[data-testid="baseButton-secondary"],
    button[data-testid="baseButton-primary"],
    [data-testid="stBaseButton-secondary"],
    [data-testid="stBaseButton-primary"],
    .stButton button,
    button[kind="primaryFormSubmit"] {
        background-color: #d4d4d4 !important;
        background-image: none !important;
        color: #1a1a1a !important;
        border: 1px solid #a3a3a3 !important;
        font-weight: 600 !important;
    }
    div.stButton > button p,
    .stButton button p,
    [data-testid="stBaseButton-secondary"] p,
    [data-testid="stBaseButton-primary"] p {
        color: #1a1a1a !important;
    }
    div.stButton > button:hover,
    button[kind="secondary"]:hover,
    button[kind="primary"]:hover,
    .stButton button:hover {
        background-color: #e8e8e8 !important;
        color: #111111 !important;
        border-color: #b0b0b0 !important;
    }
    div.stButton > button:disabled,
    .stButton button:disabled {
        background-color: #6b6b6b !important;
        color: #cfcfcf !important;
        border-color: #555555 !important;
        opacity: 1 !important;
    }
    .mail-row {
        display: grid;
        grid-template-columns: 10px auto 1fr;
        gap: 0.55rem 0.7rem;
        align-items: center;
        padding: 0.75rem 0.5rem;
        border-bottom: 1px solid var(--tm-border);
        background: transparent;
    }
    .mail-row:last-of-type {
        border-bottom: none;
    }
    .mail-row.mail-active {
        background: transparent;
        border-radius: 0;
        border-bottom-color: var(--tm-border);
    }
    .st-key-panel_inbox div[class*="st-key-review_"] {
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        height: 100%;
        min-height: 3.1rem;
    }
    .st-key-panel_inbox div[class*="st-key-review_"] button,
    .st-key-panel_inbox button[kind="tertiary"],
    .st-key-panel_inbox [data-testid="stBaseButton-tertiary"],
    .st-key-panel_inbox [data-testid="baseButton-tertiary"] {
        background: #2A3648 !important;
        background-image: none !important;
        color: #d4d4d4 !important;
        border: 1px solid #1A2332 !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        min-height: 2.15rem !important;
        height: 2.15rem !important;
        padding: 0 0.85rem !important;
        line-height: 1 !important;
        margin: 0 !important;
        border-radius: 6px !important;
    }
    .st-key-panel_inbox div[class*="st-key-review_"] button p,
    .st-key-panel_inbox [data-testid="stBaseButton-tertiary"] p,
    .st-key-panel_inbox [data-testid="baseButton-tertiary"] p {
        color: #d4d4d4 !important;
        font-size: 0.85rem !important;
        font-weight: 600 !important;
    }
    .st-key-panel_inbox div[class*="st-key-review_"] button:hover,
    .st-key-panel_inbox [data-testid="stBaseButton-tertiary"]:hover {
        color: #f5f5f5 !important;
        border-color: #0F1419 !important;
        background: #243041 !important;
    }
    .mail-unread-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #93c5fd;
        margin-top: 0;
        align-self: center;
    }
    .mail-unread-dot.read {
        background: transparent;
        border: 1px solid #525252;
    }
    .mail-time {
        color: #a3a3a3;
        font-size: 1.15rem;
        font-weight: 600;
        white-space: nowrap;
        align-self: center;
        min-width: 4.2rem;
    }
    .mail-body {
        min-width: 0;
    }
    .mail-from {
        color: #a3a3a3;
        font-size: 0.95rem;
        font-weight: 400;
        line-height: 1.3;
        margin-bottom: 0.2rem;
    }
    .mail-subject {
        color: #ef4444;
        font-weight: 400;
        font-size: 0.95rem;
        line-height: 1.35;
        margin-bottom: 0;
    }
    .mail-subject-detail {
        color: #f5f5f5;
        font-weight: 400;
        font-size: 0.95rem;
    }
    .suggestion-focal {
        margin-top: 1.25rem;
        padding: 0.9rem 1rem;
        border-left: 3px solid #e5e5e5;
        background: #2A3648;
        border-radius: 0 8px 8px 0;
    }
    .suggestion-focal-label {
        color: #f5f5f5;
        font-size: 1.15rem;
        font-weight: 700;
        letter-spacing: 0.01em;
        margin-bottom: 0.35rem;
    }
    .suggestion-focal-body {
        color: #e5e5e5;
        font-size: 1.05rem;
        font-weight: 600;
        line-height: 1.45;
    }
    .st-key-panel_inbox [data-testid="stHeadingWithActionElements"] h2,
    .st-key-panel_inbox [data-testid="stHeadingWithActionElements"] h3,
    .st-key-panel_evidence_appr [data-testid="stHeadingWithActionElements"] h2,
    .st-key-panel_evidence_appr [data-testid="stHeadingWithActionElements"] h3,
    .st-key-panel_decision_log [data-testid="stHeadingWithActionElements"] h2,
    .st-key-panel_decision_log [data-testid="stHeadingWithActionElements"] h3,
    .st-key-panel_queue [data-testid="stHeadingWithActionElements"] h2,
    .st-key-panel_queue [data-testid="stHeadingWithActionElements"] h3,
    .st-key-panel_evidence_inv [data-testid="stHeadingWithActionElements"] h2,
    .st-key-panel_evidence_inv [data-testid="stHeadingWithActionElements"] h3,
    div[class*="st-key-panel_"] [data-testid="stHeadingWithActionElements"] h2,
    div[class*="st-key-panel_"] [data-testid="stHeadingWithActionElements"] h3,
    div[class*="st-key-panel_"] h2,
    .st-key-panel_inbox h2,
    .st-key-panel_evidence_appr h2,
    .st-key-panel_decision_log h2,
    .st-key-panel_queue h2,
    .st-key-panel_evidence_inv h2 {
        font-size: 1.25rem !important;
        font-weight: 700 !important;
        color: #f5f5f5 !important;
        letter-spacing: 0.01em !important;
        margin: 0 0 0.65rem 0 !important;
        padding: 0 !important;
        border: none !important;
        line-height: 1.3 !important;
    }
    .suggestion-heading {
        font-size: 1.15rem !important;
        font-weight: 700 !important;
        color: #f5f5f5 !important;
        margin: 1rem 0 0.4rem 0 !important;
        padding-left: 0.75rem !important;
        border-left: 3px solid #e5e5e5 !important;
        line-height: 1.35 !important;
    }
    .mail-preview {
        color: #a3a3a3;
        font-size: 0.82rem;
        line-height: 1.4;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    [data-testid="stSidebarNav"],
    [data-testid="stSidebarNavItems"],
    section[data-testid="stSidebarNav"] {
        display: none !important;
    }
    .sidebar-brand {
        font-size: 1.15rem;
        font-weight: 700;
        color: #f5f5f5;
        line-height: 1.25;
        margin: 0.25rem 0 0.85rem 0;
        text-align: left;
    }
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] li,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        font-weight: 400 !important;
    }
    section[data-testid="stSidebar"] strong,
    section[data-testid="stSidebar"] b {
        font-weight: 700 !important;
    }
    button[data-baseweb="tab"],
    button[role="tab"],
    [data-testid="stTab"] button,
    .stTabs [data-baseweb="tab"] {
        font-size: 1.15rem !important;
        font-weight: 600 !important;
    }
    button[data-baseweb="tab"] p,
    button[role="tab"] p,
    .stTabs [data-baseweb="tab"] p {
        font-size: 1.15rem !important;
        font-weight: 600 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load_agent() -> TourMindAgent:
    return TourMindAgent(get_settings())


def _looks_like_raw_dump(answer: str) -> bool:
    """True when Finding is stale, short-form, or missing the long write-up."""
    if not answer:
        return True
    lower = answer.lower()
    if "gross_usd=" in lower or "capacity_pct=" in lower or "forecast_usd=" in lower:
        return True
    if "artist=" in lower and "city=" in lower:
        return True
    if "decision needed" in lower or "approve to authorize" in lower:
        return True
    # Old programmer-style section titles
    if "**revenue**" in lower or "**evidence**" in lower or "**situation**" in lower:
        return True
    if lower.startswith("revenue\n") or "\nrevenue\n" in lower:
        return True
    if "suggestion based on data" not in lower:
        return True
    if "what the data shows" not in lower and "market comps" not in lower:
        if "cited policy" not in lower and "market signals" not in lower:
            return True
    if "unknown city" in lower or "artist · ?" in lower or "artist in unknown" in lower:
        return True
    # Any dollar sign → rewrite to USD wording (Streamlit KaTeX mangles $)
    if "$" in answer:
        return True
    if "vsforecast" in lower.replace(" ", "") or "∗∗" in answer:
        return True
    return False


def upgrade_result_answer(result: dict, *, question: str = "", force: bool = False) -> dict:
    """Rewrite stale/short findings into the long-form exec summary."""
    if not result:
        return result
    if not force and not _looks_like_raw_dump(result.get("answer") or ""):
        return result
    answer = build_offline_executive_summary(
        question=question or "",
        sql_rows=result.get("sql_rows") or [],
        reconciliation=(
            {"summary": result.get("reconciliation_summary"), "mismatches": True}
            if result.get("reconciliation_summary")
            else {}
        ),
        tool_results=result.get("tool_results") or [],
        chart_rows=result.get("chart_rows") or [],
        shared_venues=result.get("shared_venues") or [],
        citations=result.get("citations") or [],
        requires_approval=bool(result.get("requires_approval")),
        recommendation=result.get("recommendation"),
    )
    return {**result, "answer": answer}


def init_queue() -> list[Investigation]:
    LONGFORM_VERSION = 6  # bump when answer templates change
    if "investigations" not in st.session_state:
        st.session_state.investigations = load_demo_investigations(settings)
        # Browser refresh / new session → put one example in the Approval inbox.
        st.session_state.needs_approval_seed = True
    force_all = st.session_state.get("longform_version") != LONGFORM_VERSION
    if force_all:
        st.session_state.longform_version = LONGFORM_VERSION
    for inv in st.session_state.investigations:
        if inv.result:
            inv.result = upgrade_result_answer(
                inv.result, question=inv.question, force=True
            )
    return st.session_state.investigations


def run_investigation(inv: Investigation) -> dict:
    agent = load_agent()
    inv.status = "running"
    result = asdict(agent.run(inv.question))
    result = upgrade_result_answer(result, question=inv.question)
    inv.result = result
    # Stay in the queue as-is after Run — only To Inbox / Approve changes status
    inv.status = "pending"
    return result


def send_to_approval_inbox(inv: Investigation) -> dict:
    """Run (if needed) and place the investigation into the Approvals inbox."""
    from app.graph.graph import store_pending
    from app.graph.planner import new_approval_id

    if not inv.result:
        run_investigation(inv)

    result = dict(inv.result or {})
    result = upgrade_result_answer(result, question=inv.question)

    # Ensure HITL fields so it appears in the Approvals inbox.
    if not result.get("approval_id") or result.get("approval_status") not in (None, "pending"):
        aid = new_approval_id()
        result["approval_id"] = aid
        result["requires_approval"] = True
        result["approval_status"] = "pending"
        if not result.get("recommendation"):
            result["recommendation"] = (
                f"Review and approve action for {inv.title}"
            )
        store_pending(
            aid,
            {"thread_id": None, "question": inv.question, "result": result},
        )

    inv.result = result
    inv.status = "needs_approval"
    inv.result["removed_from_queue"] = True
    return result


def _in_approval_inbox(inv: Investigation) -> bool:
    return (
        inv.status == "needs_approval"
        and bool(inv.result)
        and bool(inv.result.get("approval_id"))
        and inv.result.get("approval_status") in (None, "pending")
    )


def _left_investigations_queue(inv: Investigation) -> bool:
    """True once an item was sent to Approvals or already decided — never reappear in Queue."""
    if _in_approval_inbox(inv):
        return True
    result = inv.result or {}
    if result.get("removed_from_queue"):
        return True
    if result.get("approval_status") in ("approved", "rejected"):
        return True
    if inv.status == "completed":
        return True
    return False


def queue_for_investigations(queue: list[Investigation]) -> list[Investigation]:
    """Queue items still available to investigate (not in/after Approvals)."""
    return [i for i in queue if not _left_investigations_queue(i)]


def queue_status_caption(inv: Investigation) -> str:
    """Status line for queue cards — never show 'Pending' or 'Completed' after Run."""
    if inv.status == "running":
        return "Running"
    if inv.status == "needs_approval":
        return "Needs approval"
    # pending / completed / other → keep the source label in the queue
    return inv.source or "Ready"


def _has_pending_approval(queue: list[Investigation]) -> bool:
    return any(
        i.status == "needs_approval"
        and i.result
        and i.result.get("approval_id")
        and i.result.get("approval_status") in (None, "pending")
        for i in queue
    )


def seed_pending_approval(queue: list[Investigation]) -> None:
    """Ensure one live HITL example sits in the Approvals inbox for demos."""
    if _has_pending_approval(queue) or not ready:
        return

    hitl = next((i for i in queue if i.id == "inv_hitl_reroute"), None)
    if not hitl:
        return

    # Don't re-add after the operator already decided this session
    if (hitl.result or {}).get("approval_status") in ("approved", "rejected"):
        return

    # Fresh session seed: clear selection / decision log
    if st.session_state.pop("needs_approval_seed", False):
        st.session_state.selected_inv = None
        st.session_state.approval_log = []
        st.session_state.pop("last_approval_decision", None)
        hitl.result = None
        hitl.status = "pending"

    # Run agents (if needed) and place in Approvals inbox
    send_to_approval_inbox(hitl)
    st.session_state.selected_inv = None


def _approval_log() -> list[dict]:
    if "approval_log" not in st.session_state:
        st.session_state.approval_log = []
    return st.session_state.approval_log


def record_approval_decision(inv: Investigation, *, approved: bool) -> None:
    """Clear inbox item and append to the decision log charted below."""
    from datetime import datetime

    aid = (inv.result or {}).get("approval_id")
    if aid:
        out = load_agent().approve(aid, approved=approved)
        inv.result = out.get("result", inv.result) or inv.result or {}
    else:
        inv.result = inv.result or {}

    status = "approved" if approved else "rejected"
    inv.status = "completed"
    inv.result["approval_status"] = status
    inv.result["removed_from_queue"] = True
    # Drop approval_id so it cannot reappear as pending.
    inv.result.pop("approval_id", None)

    rec = inv.result.get("recommendation") or inv.title
    _approval_log().append(
        {
            "time": datetime.now().strftime("%H:%M:%S"),
            "alert": inv.title,
            "decision": "Approved" if approved else "Rejected",
            "action": rec,
        }
    )
    st.session_state.last_approval_decision = (status, inv.title)


def _inbox_time_et(created_at: object | None) -> str:
    """Format inbox timestamp in US Eastern time."""
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo

    eastern = ZoneInfo("America/New_York")
    dt: datetime | None = None
    if isinstance(created_at, datetime):
        dt = created_at
    elif isinstance(created_at, str) and created_at.strip():
        raw = created_at.strip().replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(raw)
        except ValueError:
            dt = None
    if dt is None:
        dt = datetime.now(eastern)
    elif dt.tzinfo is None:
        # Demo / warehouse timestamps are wall-clock Eastern
        dt = dt.replace(tzinfo=eastern)
    else:
        dt = dt.astimezone(eastern)
    # 12-hour clock, e.g. 2:00 PM (no leading zero on hour)
    return dt.strftime("%I:%M %p").lstrip("0")


def render_approval_card(inv: Investigation) -> None:
    """Email-queue row: from / subject / preview / time + actions."""
    result = inv.result or {}
    rec = (
        result.get("recommendation")
        or inv.title
        or "High-stakes action needs sign-off."
    ).strip().rstrip(".")
    reviewing = st.session_state.get("selected_inv") == inv.id
    active = "mail-active" if reviewing else ""
    when = _inbox_time_et(getattr(inv, "created_at", None))

    agent_from = inv.source or "tour_ops_planner"
    subject = (
        f'Needs Review: <span class="mail-subject-detail">{rec}</span>'
    )

    col_msg, col_open = st.columns([0.86, 0.14], gap="small", vertical_alignment="center")
    with col_msg:
        st.markdown(
            f'<div class="mail-row {active}">'
            f'<div class="mail-unread-dot{"" if not reviewing else " read"}"></div>'
            f'<div class="mail-time">{when}</div>'
            f'<div class="mail-body">'
            f'<div class="mail-from">From Agent: {agent_from}</div>'
            f'<div class="mail-subject">{subject}</div>'
            f"</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
    with col_open:
        if not reviewing:
            if st.button(
                "Open",
                key=f"review_{inv.id}",
                type="tertiary",
                use_container_width=True,
            ):
                st.session_state.selected_inv = inv.id
                st.rerun()

    if reviewing:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Approve", key=f"appr_{inv.id}", use_container_width=True):
                record_approval_decision(inv, approved=True)
                st.session_state.selected_inv = None
                st.rerun()
        with c2:
            if st.button("Reject", key=f"rej_{inv.id}", use_container_width=True):
                record_approval_decision(inv, approved=False)
                st.session_state.selected_inv = None
                st.rerun()


def render_approval_showcase() -> None:
    """Empty-inbox state with optional HITL demo trigger."""
    st.caption("No messages.")
    if st.button("Load demo approval", disabled=not ready):
        queue = st.session_state.investigations
        hitl = next((i for i in queue if i.id == "inv_hitl_reroute"), None)
        if hitl:
            hitl.status = "pending"
            hitl.result = None
            with st.spinner("Loading…"):
                run_investigation(hitl)
            st.session_state.selected_inv = None
            st.rerun()


def render_decision_log() -> None:
    """Always-visible decision log table (no scroll / no expander)."""
    log = _approval_log()
    st.subheader(f"Decision Log{' · ' + str(len(log)) if log else ''}")
    if not log:
        st.caption("Approve or Reject an inbox item to add a row here.")
        return
    df = pd.DataFrame(reversed(log))
    # Clean column order / labels
    rename = {
        "time": "Time",
        "alert": "Alert",
        "decision": "Decision",
        "action": "Action",
    }
    df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
    cols = [c for c in ("Time", "Alert", "Decision", "Action") if c in df.columns]
    st.dataframe(
        df[cols] if cols else df,
        use_container_width=True,
        hide_index=True,
        height=min(56 + 35 * max(len(df), 1), 220),
    )


def _strip_situation_heading(answer: str) -> str:
    """Drop the Situation heading; keep the paragraph under it."""
    if not answer:
        return answer
    for heading in ("**Situation**\n", "**Situation**\r\n", "**Situation**"):
        if answer.startswith(heading):
            return answer[len(heading) :].lstrip("\n")
        if heading in answer:
            return answer.replace(heading, "", 1).replace("\n\n\n", "\n\n", 1)
    return answer


def _strip_old_decision_close(answer: str) -> str:
    """Remove legacy Decision needed / Takeaway / approve-reject footer."""
    if not answer:
        return answer
    cut_markers = (
        "\n**Decision needed**",
        "\n### Decision needed",
        "\nDecision needed",
        "**Decision needed**",
        "\n**Takeaway**",
        "\n### Takeaway",
        "**Takeaway**",
        "\nApprove to authorize",
    )
    cut_at = None
    for marker in cut_markers:
        idx = answer.find(marker)
        if idx != -1 and (cut_at is None or idx < cut_at):
            cut_at = idx
    if cut_at is not None:
        return answer[:cut_at].rstrip()
    return answer


def _split_suggestion(answer: str) -> tuple[str, str | None]:
    """Split body from the Suggestion based on data close."""
    if not answer:
        return answer, None
    for marker in (
        "### Suggestion based on data",
        "**Suggestion based on data**",
        "Suggestion based on data",
    ):
        if marker in answer:
            body, _, rest = answer.partition(marker)
            suggestion = rest.lstrip("\n#: ").strip()
            for dump in ("**Billboard chart context:**", "**Venue graph context:**"):
                if dump in suggestion:
                    suggestion = suggestion.split(dump, 1)[0].rstrip()
            if suggestion.startswith("**") and suggestion.endswith("**"):
                suggestion = suggestion[2:-2].strip()
            if suggestion.startswith("**"):
                suggestion = suggestion[2:]
            if suggestion.endswith("**"):
                suggestion = suggestion[:-2]
            return body.rstrip(), suggestion.strip() or None
    return answer, None


def render_live_agent_panel(
    selected: Investigation | None,
    *,
    empty_hint: str,
) -> None:
    """Evidence panel: finding + focal suggestion (both tabs)."""
    st.subheader("Investigation Evidence")
    if selected:
        if selected.result:
            # Always refresh stale findings before display
            selected.result = upgrade_result_answer(
                dict(selected.result), question=selected.question, force=True
            )
            result = selected.result
            answer = _strip_situation_heading(result.get("answer") or "")
            answer = _strip_old_decision_close(answer)
            body, suggestion = _split_suggestion(answer)
            body = _strip_old_decision_close(body or "")
            # Fallback: recommendation field if suggestion section missing
            if not suggestion:
                suggestion = (result.get("recommendation") or "").strip() or None
            if body:
                st.markdown(body)
            if suggestion:
                st.markdown("---")
                st.markdown(
                    '<div class="suggestion-heading">Suggestion based on data</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(f"**{suggestion.rstrip('.')}.**")
            elif not body:
                st.markdown("_No answer yet._")
        else:
            st.info("Select an investigation and click **Details** to see agent evidence.")
    else:
        st.info(empty_hint)




# ── Header ──────────────────────────────────────────────────────────────────
st.title("TourMind Agent Command Center")
st.caption("Alert Queue · Agent Investigations · Approval Inbox")

queue = init_queue()
seed_pending_approval(queue)
visible_queue = queue_for_investigations(queue)
needs_approval = sum(1 for i in queue if _in_approval_inbox(i))
_log = _approval_log()
accepted = sum(1 for e in _log if e.get("decision") == "Approved")
rejected = sum(1 for e in _log if e.get("decision") == "Rejected")

# KPIs match Approvals panel width (90%) and stay centered
_, col_kpi, _ = st.columns([0.05, 0.9, 0.05])
with col_kpi:
    st.markdown(
        f"""
        <div class="kpi-row">
          <div class="kpi-tile"><div class="kpi-label">Queue</div><div class="kpi-value">{len(visible_queue)}</div></div>
          <div class="kpi-tile"><div class="kpi-label">Needs Approval</div><div class="kpi-value">{needs_approval}</div></div>
          <div class="kpi-tile"><div class="kpi-label">Accepted</div><div class="kpi-value">{accepted}</div></div>
          <div class="kpi-tile"><div class="kpi-label">Rejected</div><div class="kpi-value">{rejected}</div></div>
          <div class="kpi-tile"><div class="kpi-label">System</div><div class="kpi-value">{"Ready" if ready else "Setup"}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.divider()

if "selected_inv" not in st.session_state:
    st.session_state.selected_inv = None

selected = next(
    (i for i in queue if i.id == st.session_state.get("selected_inv")),
    None,
)

tab_approvals, tab_investigations = st.tabs(
    ["Approvals", "Investigations"]
)

with tab_approvals:
    # Same 90% centered width as KPIs
    _, col_appr, _ = st.columns([0.05, 0.9, 0.05])
    with col_appr:
        with st.container(border=True, key="panel_inbox"):
            n_pending = sum(
                1
                for i in queue
                if i.status == "needs_approval"
                and i.result
                and i.result.get("approval_id")
                and i.result.get("approval_status") in (None, "pending")
            )
            st.subheader(f"Inbox{' · ' + str(n_pending) if n_pending else ''}")
            approval_items = [
                i
                for i in queue
                if i.status == "needs_approval"
                and i.result
                and i.result.get("approval_id")
                and i.result.get("approval_status") in (None, "pending")
            ]
            if approval_items:
                for inv in approval_items:
                    render_approval_card(inv)
            else:
                render_approval_showcase()

        st.markdown('<div class="panel-gap"></div>', unsafe_allow_html=True)

        with st.container(border=True, key="panel_evidence_appr"):
            render_live_agent_panel(
                selected,
                empty_hint="Select a message and click **Open** to review evidence.",
            )

        st.markdown('<div class="panel-gap"></div>', unsafe_allow_html=True)

        with st.container(border=True, key="panel_decision_log"):
            render_decision_log()

with tab_investigations:
    # Email layout: narrow queue left, evidence right
    col_queue, col_evidence = st.columns([0.32, 0.68], gap="medium")

    inv_selected = next(
        (i for i in visible_queue if i.id == st.session_state.get("selected_inv")),
        None,
    )
    # Match evidence height to queue when nothing is selected / no result yet
    inv_panel_h = max(480, 90 + max(len(visible_queue), 1) * 150)

    with col_queue:
        with st.container(border=True, height=inv_panel_h, key="panel_queue"):
            st.subheader("Queue")
            for inv in visible_queue:
                color = priority_color(inv.priority)
                is_selected = st.session_state.selected_inv == inv.id
                border = "inv-selected" if is_selected else ""
                st.markdown(
                    f'<div class="inv-card {border}">'
                    f'<span class="priority-dot" style="background:{color}"></span>'
                    f'<strong style="color:#f5f5f5">{inv.title}</strong><br/>'
                    f'<small style="color:#c8cdd4">{queue_status_caption(inv)}</small></div>',
                    unsafe_allow_html=True,
                )
                b1, b2 = st.columns(2)
                with b1:
                    if st.button(
                        "Details",
                        key=f"run_{inv.id}",
                        disabled=not ready,
                        use_container_width=True,
                    ):
                        if not inv.result:
                            with st.spinner("Investigating…"):
                                run_investigation(inv)
                        st.session_state.selected_inv = inv.id
                        st.rerun()
                with b2:
                    if st.button(
                        "To Inbox",
                        key=f"inbox_{inv.id}",
                        disabled=not ready,
                        use_container_width=True,
                    ):
                        with st.spinner("Sending…"):
                            send_to_approval_inbox(inv)
                        st.session_state.selected_inv = None
                        st.toast(f"Sent to Approvals: {inv.title}")
                        st.rerun()

    with col_evidence:
        # Always match queue height; scroll inside if finding is longer
        with st.container(border=True, height=inv_panel_h, key="panel_evidence_inv"):
            render_live_agent_panel(
                inv_selected,
                empty_hint="Pick an alert on the left, then **Details** to see evidence here.",
            )
