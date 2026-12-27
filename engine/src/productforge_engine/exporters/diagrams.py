"""Diagram exporters for Mermaid (.mmd) and sequencediagram.org (.sd)."""

from __future__ import annotations

import re
from pathlib import Path

from ..models.artifacts import MermaidDiagram, SequenceDiagramSpec


def _safe_filename(name: str, default_ext: str) -> str:
    stem = re.sub(r"[^a-zA-Z0-9_-]+", "-", Path(name).stem).strip("-").lower() or "diagrama"
    return f"{stem}{default_ext}"


def export_mermaid_file(diagrams_dir: Path, diagram: MermaidDiagram) -> Path:
    diagrams_dir.mkdir(parents=True, exist_ok=True)
    target = diagrams_dir / _safe_filename(diagram.filename, ".mmd")
    code = diagram.code.strip()
    # Strip accidental markdown code fences if a model included them
    if code.startswith("```"):
        code = re.sub(r"^```(?:mermaid)?\s*", "", code)
        code = re.sub(r"\s*```$", "", code)
    target.write_text(code.strip() + "\n", encoding="utf-8")
    return target


def export_sequence_diagram_file(diagrams_dir: Path, spec: SequenceDiagramSpec) -> Path:
    """Write a native sequencediagram.org `.sd` text file ready to paste/import."""
    diagrams_dir.mkdir(parents=True, exist_ok=True)
    target = diagrams_dir / _safe_filename(spec.filename, ".sd")
    syntax = spec.sequencediagram_org_syntax.strip()
    if syntax.startswith("```"):
        syntax = re.sub(r"^```[a-zA-Z]*\s*", "", syntax)
        syntax = re.sub(r"\s*```$", "", syntax)
    if not syntax.lower().startswith("title "):
        syntax = f"title {spec.title}\n\n{syntax}"
    target.write_text(syntax.strip() + "\n", encoding="utf-8")
    return target
