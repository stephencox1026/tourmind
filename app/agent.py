"""Agent orchestration entrypoint."""

from __future__ import annotations

import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any

from langgraph.types import Command  # noqa: F401 — reserved for resume/HITL

from .config import Settings, get_settings
from .guardrails.validators import validate_input
from .observability.metrics import record_query
from .tools import init_tools
from .warehouse import save_agent_run
from .graph.graph import get_compiled, pop_pending, store_pending
from .graph.state import AgentState


@dataclass
class QueryResult:
    answer: str
    route: str
    variant: str
    trace: list[dict] = field(default_factory=list)
    citations: list[dict] = field(default_factory=list)
    sql: str | None = None
    sql_rows: list[dict] = field(default_factory=list)
    chart_rows: list[dict] = field(default_factory=list)
    shared_venues: list[dict] = field(default_factory=list)
    reconciliation_summary: str | None = None
    recommendation: str | None = None
    requires_approval: bool = False
    approval_id: str | None = None
    approval_status: str | None = None
    guardrail_block: str | None = None
    offline: bool = False
    latency_ms: float = 0.0
    cost_usd: float = 0.0
    run_id: str = ""
    error: str | None = None


class TourMindAgent:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        init_tools(self.settings)

    def run(self, question: str, *, thread_id: str | None = None) -> QueryResult:
        run_id = str(uuid.uuid4())[:8]
        t0 = time.perf_counter()

        guard = validate_input(question)
        if not guard.allowed:
            record_query(blocked=True, variant="n/a", latency_ms=0)
            return QueryResult(
                answer=f"Input blocked by guardrails: {guard.reason}",
                route="blocked",
                variant="n/a",
                guardrail_block=guard.reason,
                offline=self.settings.is_offline,
                run_id=run_id,
            )

        compiled, variant = get_compiled(self.settings)
        tid = thread_id or run_id
        config = {"configurable": {"thread_id": tid}}

        init_state: AgentState = {
            "question": question,
            "tool_results": [],
            "trace": [],
            "variant": variant,
            "entities": {},
            "cost_usd": 0.0,
        }

        final = compiled.invoke(init_state, config=config)
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)

        reconciliation = final.get("reconciliation") or {}
        result = QueryResult(
            answer=final.get("answer") or "",
            route="agent",
            variant=variant,
            trace=final.get("trace") or [],
            citations=final.get("citations") or [],
            sql=final.get("sql"),
            sql_rows=final.get("sql_rows") or [],
            chart_rows=final.get("chart_rows") or [],
            shared_venues=final.get("shared_venues") or [],
            reconciliation_summary=reconciliation.get("summary"),
            recommendation=final.get("recommendation"),
            requires_approval=bool(final.get("requires_approval")),
            approval_id=final.get("approval_id"),
            approval_status=final.get("approval_status"),
            guardrail_block=final.get("guardrail_block"),
            offline=self.settings.is_offline,
            latency_ms=latency_ms,
            cost_usd=float(final.get("cost_usd") or 0.0),
            run_id=run_id,
        )

        if result.requires_approval and result.approval_id:
            store_pending(
                result.approval_id,
                {"thread_id": tid, "question": question, "result": asdict(result)},
            )

        save_agent_run(
            self.settings,
            run_id=run_id,
            question=question,
            variant=variant,
            answer=result.answer,
            trace=result.trace,
            latency_ms=latency_ms,
            cost_usd=result.cost_usd,
        )
        record_query(blocked=bool(result.guardrail_block), variant=variant, latency_ms=latency_ms)
        return result

    def approve(self, approval_id: str, *, approved: bool) -> dict[str, Any]:
        pending = pop_pending(approval_id)
        if not pending:
            return {"ok": False, "error": "Unknown or expired approval_id"}
        status = "approved" if approved else "rejected"
        result = pending["result"]
        result["approval_status"] = status
        if approved and result.get("recommendation"):
            result["answer"] = (
                f"{result.get('answer', '')}\n\nApproved action: {result['recommendation']}"
            )
        elif not approved:
            result["answer"] = (
                f"{result.get('answer', '')}\n\nRecommendation rejected by operator."
            )
        return {"ok": True, "approval_status": status, "result": result}
