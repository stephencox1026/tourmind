# TourMind — Agent Command Center

[![CI](https://github.com/stephencox1026/tourmind/actions/workflows/ci.yml/badge.svg)](https://github.com/stephencox1026/tourmind/actions/workflows/ci.yml)

**Internal ops AI with human control.** TourMind is an **operations command center**: agents investigate alerts, assemble evidence, and recommend actions — then **HITL approval gates** decide what ships. NOT a chatbot.

The demo dataset is live-music tours; the transferable product is the same pattern enterprises need for internal ops, dispatch, and governed automation (investigate → evidence → approve → decision log).

> Portfolio hero for Applied AI / enablement roles. Companions: [InsightRAG](https://github.com/stephencox1026/insightrag) (knowledge + SQL), [DocPulse](https://github.com/stephencox1026/docpulse) (doc AI + monitoring).

---

## Live demo

- **App:** _Deploy via [docs/SHIP.md](docs/SHIP.md) — after Streamlit Cloud deploy, replace this line with the `*.streamlit.app` URL_  
  - Repo: [`stephencox1026/tourmind`](https://github.com/stephencox1026/tourmind)  
  - Main file: `ui/cloud_app.py`
- **How to use it:** [docs/enablement/how-to-use.html](docs/enablement/how-to-use.html) — eight-step operator walkthrough (open in a browser)
- **App screenshots:** [docs/enablement/app-walkthrough.html](docs/enablement/app-walkthrough.html) — annotated walkthrough of the command center UI
- **Demo video (Loom):** _Add link after recording_ — 3–4 min operator script in [docs/DEMO.md](docs/DEMO.md)

### Screenshots

| KPIs | Approvals inbox |
|------|-----------------|
| ![KPIs](docs/screenshots/kpis.png) | ![Inbox](docs/screenshots/inbox.png) |

| Investigations queue | Evidence |
|----------------------|----------|
| ![Queue](docs/screenshots/queue.png) | ![Evidence](docs/screenshots/evidence.png) |

---

## How this differs from Project 1 (InsightRAG)

| | InsightRAG (P1) | TourMind (P3) |
|---|---|---|
| **What you open** | Chat window | Command center dashboard |
| **Workflow** | User types any question | Alerts enter a queue → operator runs investigation → approves actions |
| **Architecture** | Single router picks docs/SQL | LangGraph: planner → tools → analyst → critic → HITL |
| **Human role** | Ask questions | Operate the system (approve reroutes, reject bad recommendations) |
| **Demo moment** | "Ask about OPS" | "Run Phoenix investigation → see evidence → approve" |

InsightRAG proves **retrieval + SQL**. TourMind proves **agent orchestration in production**.

---

## What it demonstrates

| Skill | Where |
|-------|-------|
| LangGraph multi-agent orchestration | `app/graph/` |
| HITL approval inbox + decision log | `ui/streamlit_app.py`, `app/hitl.py` |
| Tool registry (RAG, SQL, charts, anomaly) | `app/tools/` |
| Guardrails + doc-vs-SQL reconciliation | `app/guardrails.py`, `app/reconciliation.py` |
| Offline rule planner + online LLM path | `app/graph/nodes.py` |
| FastAPI + Prometheus metrics | `app/api.py` |
| Golden agent eval harness | `scripts/evaluate.py`, `docs/METRICS.md` |

Offline golden-set eval (after `make demo && make eval`) currently passes the agent harness and blocks the red-team jailbreak cases — see [docs/METRICS.md](docs/METRICS.md) for numbers **and limitations**. Treat scores as harness results, not production SLA claims.

---

## Quick start

```bash
git clone https://github.com/stephencox1026/tourmind.git
cd tourmind
python3 -m venv .venv
make install
make demo          # offline — no API keys
make test
make ui            # http://127.0.0.1:8505 (Command Center)
make api           # http://127.0.0.1:8504
```

### Streamlit Cloud

1. Connect repo `stephencox1026/tourmind`
2. Main file: **`ui/cloud_app.py`**
3. First boot seeds the offline demo automatically — no secrets required
4. Redeploy notes: [docs/SHIP.md](docs/SHIP.md)

### Online mode (Ollama)

```bash
brew services start ollama && ollama pull qwen2.5:7b
cp .env.example .env
# set TOURMIND_LLM_PROVIDER=ollama
make demo && make ui
```

---

## Architecture

```mermaid
flowchart LR
  alert[Alert_queue] --> planner[Planner]
  planner --> tools[Specialist_tools]
  tools --> analyst[Analyst]
  analyst --> critic[Critic]
  critic --> hitl[HITL_approval]
  hitl --> log[Decision_log]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DEMO.md](docs/DEMO.md).

---

## Data

Bundled cache under `data/cache/` (artists, Billboard charts, venues, tour shows, metrics). Docs in `data/docs/`. Optional `make fetch-data` for live pulls when API keys are set.

## Portfolio context

| Project | Domain | Focus |
|---------|--------|-------|
| InsightRAG | 1998 MLB | Hybrid RAG + text-to-SQL |
| DocPulse | Box office | Document ML + anomaly detection |
| **TourMind** | Live music | Agent orchestration + ops platform |

## Eval

```bash
make eval   # golden_agents.json — route + answer checks
```

## Deploy

```bash
docker compose -f deploy/docker-compose.yml up
```
