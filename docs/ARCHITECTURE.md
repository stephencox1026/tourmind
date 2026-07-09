# TourMind Architecture

## Flow

User question → input guardrails → LangGraph:

1. **Planner** — selects tools, flags HITL
2. **Tools** — rag, sql, charts, anomaly, graph
3. **Reconcile** — doc sold-out claims vs `show_metrics.capacity_pct`
4. **Analyst** — executive summary
5. **Critic** — output guardrails
6. **HITL** — approval for recommendations

## Graph variants

- **v1** — sequential tool execution (champion)
- **v2** — parallel logical plan (challenger); traffic split via `TOURMIND_AB_SPLIT`

## UI

- **Chat** (`ui/streamlit_app.py`) — user-facing Q&A + trace expanders + approval
- **Ops Console** (`ui/ops_console.py`) — operator dashboard

## Observability

- `GET /metrics` — Prometheus
- `agent_runs` table — trace persistence
- Jaeger/MLflow in docker-compose (optional local stack)
