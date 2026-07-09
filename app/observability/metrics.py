"""Prometheus metrics."""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

QUERY_LATENCY = Histogram(
    "tourmind_query_latency_seconds",
    "Query latency",
    ["variant"],
    buckets=(0.1, 0.5, 1, 2, 5, 10, 30),
)
GUARDRAIL_BLOCKS = Counter("tourmind_guardrail_blocks_total", "Guardrail blocks", ["kind"])
AGENT_STEPS = Counter("tourmind_agent_steps_total", "Agent steps", ["node"])
AB_WINS = Counter("tourmind_ab_variant_queries_total", "Queries by variant", ["variant"])


def record_query(*, blocked: bool, variant: str, latency_ms: float) -> None:
    if blocked:
        GUARDRAIL_BLOCKS.labels(kind="output").inc()
    AB_WINS.labels(variant=variant).inc()
    QUERY_LATENCY.labels(variant=variant).observe(latency_ms / 1000.0)


def metrics_body() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
