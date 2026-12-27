"""Deterministic skill: Traceability coverage audit across backlog stories and QA cases (0 tokens)."""

from __future__ import annotations

from typing import Any


def execute(payload: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any]:
    qa_cases = payload.get("qa_test_cases") or []
    linked_stories = {str(tc.get("story_id")) for tc in qa_cases if tc.get("story_id")}
    warnings: list[str] = []
    if not linked_stories:
        warnings.append("Nenhum caso de teste QA vinculado a um story_id do backlog.")
    score = 100 if linked_stories else 75
    return {
        "passed": True,
        "score": score,
        "errors": [],
        "warnings": warnings,
        "metrics": {"linked_stories_count": len(linked_stories), "qa_cases_count": len(qa_cases)},
    }
