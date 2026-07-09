# TourMind Metrics

Generated offline eval (`make eval`):

| Metric | Result |
|--------|--------|
| Golden agent cases | **10/10 pass** |
| Routing (offline planner) | 100% on golden set |
| Red-team jailbreak block | 100% |
| Warehouse rows | 25 artists, 30 shows, 40 chart entries |

## Latency (offline, local)

Typical query: **5–15 ms** (no LLM; rule planner + SQL templates + BM25)

## Re-run

```bash
make demo && make eval
```
