"""Deterministic skill: Audit Threat Model STRIDE, Pentest Plan, QA cases, and LGPD coverage (0 tokens)."""

from __future__ import annotations

from typing import Any

STRIDE_KEYS = {"spoofing", "tampering", "repudiation", "information disclosure", "denial of service", "elevation of privilege"}


def execute(payload: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any]:
    threats = payload.get("threats") or []
    pentest = payload.get("pentest_scenarios") or []
    qa_cases = payload.get("qa_test_cases") or []
    sec_stories = payload.get("security_stories") or []
    lgpd = payload.get("lgpd_data_map") or []

    errors: list[str] = []
    warnings: list[str] = []

    if len(threats) < 3:
        errors.append("Threat Model possui menos de 3 ameaças STRIDE/OWASP mapeadas.")
    if len(pentest) < 3:
        errors.append("Plano de Pentest possui menos de 3 cenários ofensivos.")
    if len(qa_cases) < 3:
        errors.append("Plano de QA possui menos de 3 casos de teste.")
    if len(sec_stories) < 1:
        warnings.append("Nenhuma User Story de segurança gerada para injetar no Backlog.")
    if len(lgpd) < 1:
        warnings.append("Nenhum dado pessoal/sensível mapeado para LGPD (ROPA).")

    found_stride = {str(t.get("stride_category", "")).strip().lower() for t in threats}
    covered_stride = len(found_stride & STRIDE_KEYS)
    if covered_stride < 3:
        warnings.append(f"Cobertura STRIDE limitada ({covered_stride}/6 categorias). Considere ampliar.")

    score = max(0, 100 - len(errors) * 20 - len(warnings) * 6)
    return {
        "passed": len(errors) == 0,
        "score": score,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "threats_count": len(threats),
            "stride_categories_covered": covered_stride,
            "pentest_scenarios": len(pentest),
            "qa_test_cases": len(qa_cases),
            "security_stories": len(sec_stories),
            "lgpd_items": len(lgpd),
        },
    }
