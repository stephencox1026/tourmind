# Demo script — TourMind (3–4 min Loom / live screen)

Goal: show **ops AI with HITL**, not a chatbot. Open with employer language (“internal ops alerts”), then run the tour dataset as the demo warehouse.

## Setup

```bash
make demo && make ui   # http://127.0.0.1:8505
```

Or use the Streamlit Cloud URL once deployed ([docs/SHIP.md](SHIP.md)).

## Loom outline (record this path)

| Time | Say / do |
|------|----------|
| 0:00–0:25 | **Frame:** “This is an internal ops command center. Agents investigate alerts and recommend actions; humans approve before anything ships. Demo data is tours — same pattern as enterprise dispatch / ops.” |
| 0:25–0:50 | Show **queue / KPIs** — “Not a chat window. Operators work a queue.” |
| 0:50–1:40 | Select **Phoenix underperformance** (or similar) → **Run**. Show planner → tools → analyst → critic. |
| 1:40–2:20 | Open **evidence / reconciliation**. “Every step is inspectable.” |
| 2:20–3:10 | Run a **HITL reroute** case → **Approval inbox** → Approve. Show **decision log**. |
| 3:10–3:40 | Optional: Metrics page. Say: “Golden-set offline eval — not a production SLA. HITL is the control plane.” |
| 3:40–4:00 | Close: “I’d map this to your ops alerts + policies; high-stakes actions stay human-gated.” |

## After recording

1. Paste Loom URL into [README.md](../README.md) under **Demo video (Loom)**
2. Keep the Streamlit Cloud app URL above it once live

## Interview one-liner

“InsightRAG is a Q&A / knowledge + SQL pattern. TourMind is the operations platform: agent teams, visible evidence, and human sign-off before actions ship.”
