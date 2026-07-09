"""Investigation queue for the Agent Command Center."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from .config import Settings


@dataclass
class Investigation:
    id: str
    title: str
    priority: str
    status: str  # pending | running | completed | needs_approval
    source: str
    question: str
    created_at: str
    result: dict[str, Any] | None = None


def load_demo_investigations(settings: Settings) -> list[Investigation]:
    path = settings.data_dir / "demo_investigations.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [Investigation(**row) for row in raw]


def priority_color(priority: str) -> str:
    return {
        "critical": "#dc2626",
        "high": "#ea580c",
        "medium": "#ca8a04",
        "low": "#65a30d",
    }.get(priority, "#6b7280")


def status_label(status: str) -> str:
    return {
        "pending": "Pending",
        "running": "Running",
        "completed": "Completed",
        "needs_approval": "Needs approval",
    }.get(status, status.title())


def trace_to_pipeline(trace: list[dict]) -> list[dict]:
    """Lightweight DAG steps for UI (no Mermaid / no CDN)."""
    if not trace:
        return [{"label": "idle", "ms": 0, "detail": "No agent run yet"}]
    steps: list[dict] = []
    for step in trace:
        steps.append(
            {
                "label": str(step.get("node") or "step"),
                "ms": step.get("latency_ms") or 0,
                "detail": (step.get("detail") or "")[:40],
            }
        )
    return steps


def trace_to_dag_mermaid(trace: list[dict]) -> str:
    """Kept for docs/tests; UI uses trace_to_pipeline instead."""
    if not trace:
        return "graph LR\n    idle[No agent run yet]"
    nodes: list[str] = []
    edges: list[str] = []
    prev = "start([Start])"
    nodes.append(prev)
    for i, step in enumerate(trace):
        node_id = f"n{i}"
        label = step.get("node", "step").replace(" ", "_")
        ms = step.get("latency_ms", 0)
        nodes.append(f'    {node_id}["{label}<br/>{ms}ms"]')
        edges.append(f"    {prev} --> {node_id}")
        prev = node_id
    nodes.append(f"    {prev} --> end_node([Done])")
    return "graph LR\n" + "\n".join(nodes + edges)
