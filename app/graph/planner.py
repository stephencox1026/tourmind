"""Rule-based and LLM planner."""

from __future__ import annotations

import re
import uuid

from ..config import Settings
from ..llm import get_llm


def plan_offline(question: str) -> tuple[list[str], bool, str | None]:
    q = question.lower()
    tools: list[str] = []

    if any(w in q for w in ("doc", "memo", "policy", "press", "release", "contract", "rider", "force majeure", "majeure")):
        tools.append("rag")
    if any(
        w in q
        for w in (
            "gross",
            "forecast",
            "attendance",
            "capacity",
            "show",
            "tour",
            "venue",
            "sql",
            "compare",
            "phoenix",
            "denver",
            "sold out",
            "sold-out",
        )
    ):
        tools.append("sql")
    if any(w in q for w in ("reroute", "recommend", "approve", "tour leg", "routing")):
        if "charts" not in tools:
            tools.append("charts")
        if "graph" not in tools:
            tools.append("graph")
        if "rag" not in tools:
            tools.append("rag")
    if any(w in q for w in ("chart", "hot 100", "billboard", "#1", "peak", "number one")):
        tools.append("charts")
    if any(w in q for w in ("britney", "backstreet", "eminem", "cher", "tlc", "christina")):
        if "charts" not in tools and "sql" not in tools:
            tools.append("charts")
    if any(w in q for w in ("anomal", "underperform", "below forecast", "flag", "rcca", "70%")):
        tools.append("anomaly")
    if any(w in q for w in ("same venue", "shared venue", "multi-hop", "also played", "graph")):
        tools.append("graph")

    if not tools:
        tools = ["sql", "rag"]

    # Reconcile when both doc and data signals present
    if "rag" in tools and "sql" in tools:
        if any(w in q for w in ("sold out", "sold-out", "reconcil", "match", "claim", "verify")):
            if "reconcile" not in tools:
                tools.append("reconcile")

    requires_approval = any(
        w in q
        for w in (
            "recommend",
            "cancel",
            "reroute",
            "approve",
            "should we",
            "cut marketing",
        )
    )
    recommendation = None
    if requires_approval:
        if "phoenix" in q and ("reroute" in q or "denver" in q or "cancel" in q):
            recommendation = "Reroute Southwest tour leg from Phoenix to Denver based on underperformance."
        else:
            recommendation = "Review underperforming tour legs and adjust routing per finance policy."

    # Dedupe preserving order
    seen: set[str] = set()
    ordered: list[str] = []
    for t in tools:
        if t not in seen and t != "reconcile":
            seen.add(t)
            ordered.append(t)

    return ordered, requires_approval, recommendation


def plan_question(settings: Settings, question: str) -> tuple[list[str], bool, str | None]:
    if settings.is_offline:
        return plan_offline(question)

    llm = get_llm(settings, role="planner")
    system = (
        "You are a tour-ops planner. Return ONLY a JSON object with keys: "
        "tools (list of: rag, sql, charts, anomaly, graph), "
        "requires_approval (bool), recommendation (string or null)."
    )
    user = f"Question: {question}"
    try:
        raw = llm.complete(system, user)
        import json

        # Extract JSON from response
        m = re.search(r"\{.*\}", raw, re.S)
        if m:
            data = json.loads(m.group())
            tools = data.get("tools") or ["sql", "rag"]
            return (
                tools,
                bool(data.get("requires_approval")),
                data.get("recommendation"),
            )
    except Exception:
        pass
    return plan_offline(question)


def new_approval_id() -> str:
    return str(uuid.uuid4())[:8]
