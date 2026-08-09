# TourMind Metrics

Generated offline eval (`make eval`):

| Metric | Result |
|--------|--------|
| Golden agent cases | **10/10 pass** |
| Routing (offline planner) | 100% on golden set |
| Red-team jailbreak block | 100% on current red-team set |
| Warehouse rows | 25 artists, 30 shows, 40 chart entries |

## Latency (offline, local)

Typical query: **5–15 ms** (no LLM; rule planner + SQL templates + BM25)

## What these numbers prove

- Offline planner routing and tool use behave as expected on the **curated golden set**
- Current red-team prompts are refused / blocked by guardrails in this harness
- The command-center loop (investigate → evidence → HITL) is exercisable end-to-end without API keys

## Limitations (read before quoting scores in interviews)

- **Golden-set / offline only.** Perfect pass rates do **not** mean the system is production-ready against novel alerts, messy real ops data, or online LLM variance.
- **Jailbreak 100%** is on a **fixed red-team list**, not an open-ended security audit or adversarial red team.
- **No real operators** have used this in production; there are no adoption, override-rate, or time-to-decision metrics from a live team.
- **Domain is a demo** (live-music tours). Transfer the architecture (agents + HITL + decision log), not the box-office/tour narrative.
- Production would add: online eval, human-feedback capture, broader failure taxonomy, and monitoring of approve/reject rates.

### Honest interview framing

> “Offline eval proves routing and guardrails on a golden set. In production I’d track override rate, false recommends, and latency under a real LLM — and keep HITL on high-stakes actions.”

## Re-run

```bash
make demo && make eval
```
