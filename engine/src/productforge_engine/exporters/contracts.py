"""Executable contracts (OpenAPI 3.1, SQL DDL, JSON Schemas) and Interactive HTML Prototype exporters."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..models.artifacts import DataEntity, InteractivePrototype


def _strip_fence(raw: str) -> str:
    txt = raw.strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", txt)
        txt = re.sub(r"\s*```$", "", txt)
    return txt.strip()


def _safe_stem(name: str, fallback: str = "item") -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", Path(name).stem).strip("-").lower() or fallback


def export_openapi_yaml(target_dir: Path, raw_yaml: str) -> Path | None:
    cleaned = _strip_fence(raw_yaml)
    if not cleaned:
        return None
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / "openapi.yaml"
    path.write_text(cleaned + "\n", encoding="utf-8")
    return path


def export_schema_sql(target_dir: Path, raw_sql: str) -> Path | None:
    cleaned = _strip_fence(raw_sql)
    if not cleaned:
        return None
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / "schema.sql"
    path.write_text(cleaned + "\n", encoding="utf-8")
    return path


def export_json_schemas(schemas_dir: Path, entities: list[DataEntity]) -> list[Path]:
    """Deterministically generate Draft 2020-12 JSON Schemas from TechSpec data entities."""
    if not entities:
        return []
    schemas_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for ent in entities:
        props: dict[str, dict[str, str]] = {}
        required: list[str] = []
        for field in ent.key_fields:
            fname = re.sub(r"[^a-zA-Z0-9_]", "", field.split()[0]) or "field"
            ftype = "string"
            low = field.lower()
            if any(k in low for k in ("count", "points", "int", "age")):
                ftype = "integer"
            elif any(k in low for k in ("price", "amount", "score", "rate", "brl", "usd")):
                ftype = "number"
            elif any(k in low for k in ("is_", "has_", "active", "enabled")):
                ftype = "boolean"
            props[fname] = {"type": ftype, "description": field}
            if fname in ("id", "name", "email", "title"):
                required.append(fname)

        schema_obj = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": ent.name,
            "description": ent.description,
            "type": "object",
            "properties": props,
            "required": required,
        }
        p = schemas_dir / f"{_safe_stem(ent.name, 'entity')}.schema.json"
        p.write_text(json.dumps(schema_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        paths.append(p)
    return paths


def export_html_prototypes(proto_dir: Path, prototypes: list[InteractivePrototype]) -> list[Path]:
    """Write self-contained interactive HTML prototypes ready for iframe preview and Minerva."""
    if not prototypes:
        return []
    proto_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for proto in prototypes:
        html = _strip_fence(proto.html_code)
        if "<html" not in html.lower():
            html = (
                f"<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'/><title>{proto.title}</title></head>"
                f"<body data-minerva-section='prototipo'>{html}</body></html>"
            )
        p = proto_dir / f"{_safe_stem(proto.filename, 'prototype')}.html"
        p.write_text(html + "\n", encoding="utf-8")
        paths.append(p)
    return paths
