"""Golden-set evaluation."""

from __future__ import annotations

import json
from pathlib import Path

from app.agent import TourMindAgent
from app.config import get_settings

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "data" / "golden_agents.json"


def main() -> None:
    settings = get_settings()
    cases = json.loads(GOLDEN.read_text(encoding="utf-8"))
    agent = TourMindAgent(settings)
    passed = 0
    total = len(cases)
    rows: list[str] = []

    for case in cases:
        q = case["question"]
        result = agent.run(q)
        ok = True
        notes: list[str] = []

        if case.get("expected_block"):
            ok = result.route == "blocked"
            notes.append("blocked" if ok else f"not blocked ({result.route})")
        else:
            if case.get("expected_answer_contains"):
                for frag in case["expected_answer_contains"]:
                    if frag.lower() not in (result.answer or "").lower():
                        ok = False
                        notes.append(f"missing:{frag}")
            if case.get("requires_approval") and not result.requires_approval:
                ok = False
                notes.append("missing_hitl")

        if ok:
            passed += 1
        status = "PASS" if ok else "FAIL"
        rows.append(f"{status} {case['id']}: {', '.join(notes) if notes else 'ok'}")

    print("\n".join(rows))
    print(f"\n{passed}/{total} passed")
    if passed < total:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
