"""Deterministic skill: Lint Mermaid and sequencediagram.org syntax (0 tokens)."""

from __future__ import annotations

import re
from typing import Any

MERMAID_HEADERS = (
    "flowchart ",
    "graph ",
    "sequencediagram",
    "erdiagram",
    "classdiagram",
    "statediagram",
    "xychart-beta",
)


def _lint_mermaid(title: str, code: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    cleaned = code.strip()
    if not cleaned:
        errors.append(f"Mermaid '{title}': código vazio.")
        return errors, warnings
    first = cleaned.splitlines()[0].strip().lower()
    if not any(first.startswith(h) for h in MERMAID_HEADERS):
        errors.append(f"Mermaid '{title}': cabeçalho não reconhecido '{first}'.")
    if "<br" in cleaned.lower() or "<div" in cleaned.lower():
        warnings.append(f"Mermaid '{title}': contém tags HTML no rótulo; prefira \\n.")
    return errors, warnings


def _lint_sequencediagram(title: str, syntax: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    lines = [ln.strip() for ln in syntax.strip().splitlines() if ln.strip()]
    if not lines:
        errors.append(f"SequenceDiagram '{title}': sintaxe vazia.")
        return errors, warnings
    if not any(ln.lower().startswith("title ") for ln in lines):
        warnings.append(f"SequenceDiagram '{title}': sem linha 'title ...' (será adicionada no export).")
    if not any("->" in ln for ln in lines):
        errors.append(f"SequenceDiagram '{title}': nenhuma interação com seta '->' encontrada.")

    depth = 0
    for ln in lines:
        low = ln.lower()
        if re.match(r"^(alt|opt|loop|group|parallel|expandable)\b", low):
            depth += 1
        elif low == "end":
            depth -= 1
            if depth < 0:
                errors.append(f"SequenceDiagram '{title}': 'end' excedente sem bloco correspondente.")
                break
    if depth > 0:
        errors.append(f"SequenceDiagram '{title}': {depth} bloco(s) alt/opt/loop sem 'end' de fechamento.")
    return errors, warnings


def execute(payload: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    checked = 0

    if "roadmap_mermaid" in payload and payload["roadmap_mermaid"]:
        checked += 1
        e, w = _lint_mermaid("roadmap.mmd", str(payload["roadmap_mermaid"]))
        errors.extend(e)
        warnings.extend(w)

    for diag in payload.get("mermaid_diagrams") or []:
        checked += 1
        e, w = _lint_mermaid(str(diag.get("title", "mermaid")), str(diag.get("code", "")))
        errors.extend(e)
        warnings.extend(w)

    for sd in payload.get("sequence_diagrams") or []:
        checked += 1
        e, w = _lint_sequencediagram(
            str(sd.get("title", "sequence")), str(sd.get("sequencediagram_org_syntax", ""))
        )
        errors.extend(e)
        warnings.extend(w)

    score = max(0, 100 - len(errors) * 25 - len(warnings) * 5)
    return {
        "passed": len(errors) == 0,
        "score": score,
        "errors": errors,
        "warnings": warnings,
        "metrics": {"diagrams_checked": checked},
    }
