"""Deterministic skill: FinOps unit economics, CapEx/OpEx, and break-even validation (0 tokens)."""

from __future__ import annotations

from typing import Any


def execute(payload: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any]:
    costs = payload.get("cost_items") or []
    tiers = payload.get("pricing_tiers") or []
    errors: list[str] = []
    warnings: list[str] = []

    one_time = 0.0
    monthly_opex = 0.0
    for c in costs:
        amt = float(c.get("amount_brl", 0))
        if amt < 0:
            errors.append(f"Custo negativo inválido em '{c.get('item')}': {amt}")
        if str(c.get("recurrence", "mensal")).lower() in ("unico", "único", "capex", "one_time"):
            one_time += amt
        else:
            monthly_opex += amt

    if not costs:
        errors.append("Nenhum item de custo (CapEx/OpEx) estimado.")
    if not tiers:
        warnings.append("Nenhum plano/modelo de monetização definido.")

    avg_ticket = 0.0
    paid = [float(t.get("monthly_price_brl", 0)) for t in tiers if float(t.get("monthly_price_brl", 0)) > 0]
    if paid:
        avg_ticket = round(sum(paid) / len(paid), 2)

    breakeven_customers = int(round((monthly_opex / avg_ticket) + 0.499)) if avg_ticket > 0 else 0
    if monthly_opex > 0 and avg_ticket > 0 and breakeven_customers > 500:
        warnings.append(f"Break-even operacional exige {breakeven_customers} clientes pagantes — revise ticket ou OpEx.")

    score = max(0, 100 - len(errors) * 25 - len(warnings) * 10)
    return {
        "passed": len(errors) == 0,
        "score": score,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "capex_brl": round(one_time, 2),
            "monthly_opex_brl": round(monthly_opex, 2),
            "avg_ticket_brl": avg_ticket,
            "breakeven_customers": breakeven_customers,
        },
    }
