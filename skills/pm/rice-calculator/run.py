"""Deterministic skill: RICE score calculation and MoSCoW sanity audit (0 tokens)."""

from __future__ import annotations

from typing import Any


def execute(payload: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any]:
    items = payload.get("scope_items") or []
    ranked: list[dict[str, Any]] = []
    warnings: list[str] = []

    for item in items:
        reach = float(item.get("rice_reach", 5))
        impact = float(item.get("rice_impact", 3))
        conf = float(item.get("rice_confidence", 0.8))
        effort = max(float(item.get("rice_effort", 1.0)), 0.5)
        score = round((reach * impact * conf) / effort, 2)
        moscow = str(item.get("moscow", "Should")).strip()

        if moscow.lower() == "must" and conf < 0.6:
            warnings.append(f"{item.get('id')}: item Must Have com confiança baixa ({conf:.0%}) — validar hipótese antes de codar.")
        if moscow.lower() == "must" and effort >= 5:
            warnings.append(f"{item.get('id')}: item Must Have com esforço alto ({effort}) — considere fatiar para o MVP.")

        ranked.append(
            {
                "id": item.get("id"),
                "feature": item.get("feature"),
                "moscow": moscow,
                "rice_score": score,
            }
        )

    ranked.sort(key=lambda r: r["rice_score"], reverse=True)
    must_count = sum(1 for r in ranked if r["moscow"].lower() == "must")
    if items and must_count / len(items) > 0.75:
        warnings.append(
            f"{must_count}/{len(items)} itens estão marcados como Must Have (>75%). Considere apertar o recorte do MVP."
        )

    return {
        "passed": len(warnings) == 0,
        "score": max(60, 100 - len(warnings) * 10),
        "warnings": warnings,
        "errors": [],
        "metrics": {"total_items": len(items), "must_count": must_count, "top_ranked": ranked[:5]},
    }
