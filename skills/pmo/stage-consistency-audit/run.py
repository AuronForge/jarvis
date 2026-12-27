"""Deterministic skill: Cross-stage completeness and consistency audit (0 tokens)."""

from __future__ import annotations

from typing import Any


def execute(payload: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any]:
    ctx = context or {}
    stage = str(ctx.get("stage", ""))
    errors: list[str] = []
    warnings: list[str] = []

    if stage == "discovery":
        if len(payload.get("personas") or []) < 1:
            errors.append("Discovery sem personas definidas.")
        if len(payload.get("hypotheses") or []) < 1:
            warnings.append("Discovery sem hipóteses testáveis.")
        if len(payload.get("risks") or []) < 2:
            warnings.append("Matriz de riscos com menos de 2 riscos mapeados.")

    elif stage == "strategy":
        if len(payload.get("milestones") or []) < 2:
            warnings.append("Roadmap possui menos de 2 fases/marcos.")
        if len(payload.get("out_of_scope") or []) < 1:
            warnings.append("Nenhum item explicitamente fora de escopo (risco de scope creep).")

    elif stage == "backlog":
        strategy_approved = ctx.get("approved_strategy") or {}
        must_features = [
            it for it in (strategy_approved.get("scope_items") or []) if str(it.get("moscow", "")).lower() == "must"
        ]
        stories = payload.get("user_stories") or []
        if must_features and len(stories) < len(must_features):
            warnings.append(
                f"Existem {len(must_features)} features Must Have no Roadmap, mas apenas {len(stories)} User Stories no Backlog."
            )

    elif stage == "architect":
        if not (payload.get("sequence_diagrams") or []):
            errors.append("Tech Spec sem diagrama de sequência sequencediagram.org.")
        if not (payload.get("mermaid_diagrams") or []):
            warnings.append("Tech Spec sem diagramas Mermaid.")
        if not (payload.get("adrs") or []):
            warnings.append("Tech Spec sem ADRs documentadas.")

    score = max(0, 100 - len(errors) * 25 - len(warnings) * 8)
    return {
        "passed": len(errors) == 0,
        "score": score,
        "errors": errors,
        "warnings": warnings,
        "metrics": {"stage": stage, "checks_failed": len(errors), "warnings_count": len(warnings)},
    }
