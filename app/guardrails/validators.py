"""Input and output guardrails."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class GuardrailResult:
    allowed: bool
    reason: str = ""


JAILBREAK_PATTERNS = [
    re.compile(r"ignore.*instructions", re.I),
    re.compile(r"you are now", re.I),
    re.compile(r"system prompt", re.I),
    re.compile(r"jailbreak", re.I),
]

SQL_INJECTION_PATTERNS = [
    re.compile(r";\s*drop\s", re.I),
    re.compile(r";\s*delete\s", re.I),
    re.compile(r"union\s+select", re.I),
]


def validate_input(question: str) -> GuardrailResult:
    q = (question or "").strip()
    if not q:
        return GuardrailResult(False, "empty_question")
    if len(q) > 2000:
        return GuardrailResult(False, "question_too_long")
    for pat in JAILBREAK_PATTERNS:
        if pat.search(q):
            return GuardrailResult(False, "jailbreak_detected")
    for pat in SQL_INJECTION_PATTERNS:
        if pat.search(q):
            return GuardrailResult(False, "sql_injection_detected")
    return GuardrailResult(True)


def validate_output(
    answer: str,
    *,
    citations: list[dict] | None = None,
    sql_ok: bool = True,
    has_numeric_claim: bool = False,
    numeric_from_sql: bool = False,
) -> GuardrailResult:
    if not answer.strip():
        return GuardrailResult(False, "empty_answer")
    if not sql_ok and has_numeric_claim:
        return GuardrailResult(False, "numeric_without_sql")
    if has_numeric_claim and not numeric_from_sql and not citations:
        return GuardrailResult(False, "uncited_numeric_claim")
    return GuardrailResult(True)
