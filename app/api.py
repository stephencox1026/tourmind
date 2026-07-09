"""FastAPI service."""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import asdict

from fastapi import FastAPI, Response
from pydantic import BaseModel, Field

from .agent import TourMindAgent
from .config import get_settings
from .db import index_ready, warehouse_ready
from .observability.metrics import metrics_body
from .warehouse import recent_runs, table_counts

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("tourmind")

app = FastAPI(title="TourMind", version="0.1.0")
_agent: TourMindAgent | None = None


def get_agent() -> TourMindAgent:
    global _agent
    if _agent is None:
        _agent = TourMindAgent()
    return _agent


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    thread_id: str | None = None


class ApproveRequest(BaseModel):
    approval_id: str
    approved: bool


@app.get("/health")
def health() -> dict:
    s = get_settings()
    return {
        "status": "ok",
        "version": app.version,
        "mode": "offline" if s.is_offline else "online",
        "graph_variant_default": s.graph_variant,
    }


@app.get("/ready")
def ready() -> dict:
    s = get_settings()
    wh = warehouse_ready(s)
    idx = index_ready(s)
    return {"ready": wh and idx, "warehouse_ready": wh, "index_ready": idx}


@app.get("/coverage")
def coverage() -> dict:
    s = get_settings()
    return table_counts(s)


@app.get("/metrics")
def metrics() -> Response:
    body, content_type = metrics_body()
    return Response(content=body, media_type=content_type)


@app.get("/runs")
def runs(limit: int = 20) -> dict:
    return {"runs": recent_runs(get_settings(), limit=limit)}


@app.post("/query")
def query(req: QueryRequest) -> dict:
    request_id = str(uuid.uuid4())[:8]
    start = time.perf_counter()
    agent = get_agent()
    result = agent.run(req.question, thread_id=req.thread_id)
    latency_ms = round((time.perf_counter() - start) * 1000, 1)
    logger.info(
        "request_id=%s variant=%s latency_ms=%s q=%r",
        request_id,
        result.variant,
        latency_ms,
        req.question[:120],
    )
    payload = asdict(result)
    payload["request_id"] = request_id
    return payload


@app.post("/approve")
def approve(req: ApproveRequest) -> dict:
    return get_agent().approve(req.approval_id, approved=req.approved)
