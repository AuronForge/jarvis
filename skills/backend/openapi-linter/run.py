"""Deterministic skill: Parse and validate OpenAPI 3.x YAML contract (0 tokens)."""

from __future__ import annotations

from typing import Any

import yaml

VALID_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}


def execute(payload: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any]:
    raw_yaml = str(payload.get("openapi_yaml") or "").strip()
    errors: list[str] = []
    warnings: list[str] = []
    endpoints_count = 0

    if not raw_yaml:
        return {
            "passed": False,
            "score": 40,
            "errors": ["Contrato openapi_yaml ausente na Tech Spec."],
            "warnings": [],
            "metrics": {"endpoints_count": 0},
        }

    try:
        spec = yaml.safe_load(raw_yaml)
    except yaml.YAMLError as exc:
        return {
            "passed": False,
            "score": 20,
            "errors": [f"YAML inválido em openapi.yaml: {exc}"],
            "warnings": [],
            "metrics": {"endpoints_count": 0},
        }

    if not isinstance(spec, dict):
        errors.append("openapi.yaml não representa um objeto YAML.")
    else:
        ver = str(spec.get("openapi", ""))
        if not ver.startswith("3."):
            errors.append(f"Versão OpenAPI esperada '3.x', encontrada '{ver}'.")
        if not isinstance(spec.get("info"), dict) or not spec["info"].get("title"):
            errors.append("Seção 'info.title' obrigatória ausente.")
        paths = spec.get("paths")
        if not isinstance(paths, dict) or not paths:
            errors.append("Nenhuma rota definida em 'paths'.")
        else:
            for route, methods in paths.items():
                if not str(route).startswith("/"):
                    warnings.append(f"Rota '{route}' deveria iniciar com '/'.")
                if isinstance(methods, dict):
                    for m_name, op in methods.items():
                        if m_name.lower() in VALID_METHODS:
                            endpoints_count += 1
                            if not isinstance(op, dict) or not op.get("responses"):
                                warnings.append(f"{m_name.upper()} {route}: sem 'responses' declaradas.")

    score = max(0, 100 - len(errors) * 25 - len(warnings) * 5)
    return {
        "passed": len(errors) == 0,
        "score": score,
        "errors": errors,
        "warnings": warnings,
        "metrics": {"endpoints_count": endpoints_count},
    }
