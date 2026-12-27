"""Deterministic skill: Validate SQL DDL statements, primary keys, and balanced parens (0 tokens)."""

from __future__ import annotations

import re
from typing import Any


def execute(payload: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any]:
    sql = str(payload.get("schema_sql") or "").strip()
    errors: list[str] = []
    warnings: list[str] = []

    if not sql:
        return {
            "passed": False,
            "score": 40,
            "errors": ["Script schema_sql ausente na Tech Spec."],
            "warnings": [],
            "metrics": {"tables_count": 0},
        }

    tables = re.findall(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.\"`]+)", sql, re.IGNORECASE)
    if not tables:
        errors.append("Nenhuma instrução CREATE TABLE encontrada em schema.sql.")
    if sql.count("(") != sql.count(")"):
        errors.append(f"Parênteses desbalanceados em schema.sql: '('={sql.count('(')} vs ')'={sql.count(')')}.")
    if not re.search(r"PRIMARY\s+KEY", sql, re.IGNORECASE):
        warnings.append("Nenhuma constraint PRIMARY KEY encontrada em schema.sql.")
    if not re.search(r"CREATE\s+(?:UNIQUE\s+)?INDEX", sql, re.IGNORECASE):
        warnings.append("Nenhum índice (CREATE INDEX) definido para consultas críticas.")
    if re.search(r"\bDROP\s+DATABASE\b", sql, re.IGNORECASE):
        errors.append("Comando destrutivo 'DROP DATABASE' não permitido em schema.sql.")

    score = max(0, 100 - len(errors) * 25 - len(warnings) * 5)
    return {
        "passed": len(errors) == 0,
        "score": score,
        "errors": errors,
        "warnings": warnings,
        "metrics": {"tables_count": len(tables), "tables": tables},
    }
