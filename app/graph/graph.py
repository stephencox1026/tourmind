"""Compile LangGraph workflows (v1 sequential, v2 parallel)."""

from __future__ import annotations

import random
from functools import partial
from typing import Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from ..config import Settings
from .nodes import (
    analyst_node,
    critic_node,
    hitl_gate_node,
    parallel_research_data_node,
    planner_node,
    reconcile_node,
    research_data_node,
)
from .state import AgentState

_checkpointer = MemorySaver()
_pending: dict[str, dict] = {}


def _needs_reconcile(state: AgentState) -> bool:
    plan = state.get("plan") or []
    q = (state.get("question") or "").lower()
    return "reconcile" in plan or any(
        w in q for w in ("sold out", "sold-out", "reconcil", "verify", "claim")
    )


def _route_after_tools(state: AgentState) -> Literal["reconcile", "analyst"]:
    return "reconcile" if _needs_reconcile(state) else "analyst"


def build_graph(settings: Settings, *, variant: str | None = None) -> StateGraph:
    v = (variant or settings.graph_variant or "v1").lower()
    g = StateGraph(AgentState)

    g.add_node("planner", partial(planner_node, settings))
    if v == "v2":
        g.add_node("tools", partial(parallel_research_data_node, settings))
    else:
        g.add_node("tools", partial(research_data_node, settings))
    g.add_node("reconcile", partial(reconcile_node, settings))
    g.add_node("analyst", partial(analyst_node, settings))
    g.add_node("critic", partial(critic_node, settings))
    g.add_node("hitl", partial(hitl_gate_node, settings))

    g.set_entry_point("planner")
    g.add_edge("planner", "tools")
    g.add_conditional_edges("tools", _route_after_tools, {"reconcile": "reconcile", "analyst": "analyst"})
    g.add_edge("reconcile", "analyst")
    g.add_edge("analyst", "critic")
    g.add_edge("critic", "hitl")
    g.add_edge("hitl", END)
    return g


def pick_variant(settings: Settings) -> str:
    if random.random() < settings.ab_split:
        return "v1"
    return "v2"


def get_compiled(settings: Settings, *, variant: str | None = None):
    v = variant or pick_variant(settings)
    graph = build_graph(settings, variant=v)
    return graph.compile(checkpointer=_checkpointer), v


def store_pending(approval_id: str, payload: dict) -> None:
    _pending[approval_id] = payload


def pop_pending(approval_id: str) -> dict | None:
    return _pending.pop(approval_id, None)
