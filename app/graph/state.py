"""LangGraph agent state."""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict


class AgentState(TypedDict, total=False):
    question: str
    plan: list[str]
    tool_results: Annotated[list[dict], operator.add]
    trace: Annotated[list[dict], operator.add]
    citations: list[dict]
    sql: str | None
    sql_rows: list[dict]
    chart_rows: list[dict]
    shared_venues: list[dict]
    reconciliation: dict | None
    draft_answer: str
    answer: str
    recommendation: str | None
    requires_approval: bool
    approval_status: str | None  # pending | approved | rejected
    approval_id: str | None
    guardrail_block: str | None
    variant: str
    entities: dict[str, str]
    cost_usd: float
    error: str | None
