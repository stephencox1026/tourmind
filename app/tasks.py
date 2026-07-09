"""Celery async investigation tasks."""

from __future__ import annotations

from celery import Celery

from app.config import get_settings

settings = get_settings()
app = Celery("tourmind", broker=settings.redis_url, backend=settings.redis_url)
app.conf.task_track_started = True


@app.task(bind=True)
def investigate_tour_leg(self, artist: str, region: str = "US") -> dict:
    from app.agent import TourMindAgent

    agent = TourMindAgent()
    q = f"Run full audit for {artist} tour leg in {region} — flag anomalies and summarize"
    self.update_state(state="PROGRESS", meta={"step": "planner"})
    result = agent.run(q)
    return {
        "answer": result.answer,
        "trace_steps": len(result.trace),
        "variant": result.variant,
    }
