"""Dynamic loader and executor for versionable SKILL.md + deterministic run.py skills."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from typing import Any

import yaml

from .models import SkillDefinition, SkillExecutionResult, SkillKind

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.DOTALL)


def _parse_skill_md(path: Path) -> SkillDefinition:
    raw = path.read_text(encoding="utf-8")
    meta: dict[str, Any] = {}
    body = raw.strip()
    match = _FRONTMATTER_RE.match(raw)
    if match:
        meta = yaml.safe_load(match.group(1)) or {}
        body = match.group(2).strip()

    skill_id = str(meta.get("id") or path.parent.name)
    kind_raw = str(meta.get("kind", "ai")).lower()
    kind = SkillKind(kind_raw) if kind_raw in ("ai", "deterministic", "hybrid") else SkillKind.AI

    entrypoint = meta.get("entrypoint")
    if entrypoint:
        ep_path = (path.parent / str(entrypoint)).resolve()
        entrypoint_str = str(ep_path) if ep_path.exists() else None
    else:
        default_py = (path.parent / "run.py").resolve()
        entrypoint_str = str(default_py) if default_py.exists() else None

    return SkillDefinition(
        id=skill_id,
        name=str(meta.get("name") or skill_id),
        kind=kind,
        roles=[str(r) for r in (meta.get("roles") or [])],
        stages=[str(s) for s in (meta.get("stages") or [])],
        description=str(meta.get("description") or ""),
        instructions=body,
        entrypoint=entrypoint_str,
        source_path=str(path),
    )


class SkillRegistry:
    """Discovers and runs AI, Deterministic, and Hybrid skills from `skills/`."""

    def __init__(self, skills_dir: Path) -> None:
        self.skills_dir = skills_dir
        self._skills: dict[str, SkillDefinition] = {}
        self.reload()

    def reload(self) -> None:
        self._skills.clear()
        if not self.skills_dir.exists():
            return
        for skill_md in sorted(self.skills_dir.rglob("SKILL.md")):
            try:
                skill = _parse_skill_md(skill_md)
                self._skills[skill.id] = skill
            except Exception:
                continue

    def list_skills(self) -> list[SkillDefinition]:
        return list(self._skills.values())

    def get(self, skill_id: str) -> SkillDefinition | None:
        return self._skills.get(skill_id)

    def skills_for_stage(self, stage: str, kind: SkillKind | None = None) -> list[SkillDefinition]:
        results = [s for s in self._skills.values() if stage in s.stages]
        if kind is not None:
            results = [s for s in results if s.kind == kind]
        return results

    def run_deterministic_skill(
        self,
        skill_id: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> SkillExecutionResult:
        skill = self._skills.get(skill_id)
        if not skill:
            raise ValueError(f"Skill '{skill_id}' não encontrada.")
        if not skill.entrypoint:
            raise ValueError(f"Skill '{skill_id}' não possui executor determinístico (run.py).")

        ep = Path(skill.entrypoint)
        spec = importlib.util.spec_from_file_location(f"jarvis_skill_{skill.id.replace('-', '_')}", ep)
        if not spec or not spec.loader:
            raise RuntimeError(f"Falha ao carregar executor da skill '{skill.id}'.")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        execute_fn = getattr(mod, "execute", None)
        if not callable(execute_fn):
            raise RuntimeError(f"Executor '{ep}' da skill '{skill.id}' não define função execute(payload, context).")

        out = execute_fn(payload, context or {})
        return SkillExecutionResult(
            skill_id=skill.id,
            skill_name=skill.name,
            kind=skill.kind,
            passed=bool(out.get("passed", True)),
            score=int(out.get("score", 100)),
            errors=[str(e) for e in (out.get("errors") or [])],
            warnings=[str(w) for w in (out.get("warnings") or [])],
            metrics=dict(out.get("metrics") or {}),
        )

    def run_deterministic_for_stage(
        self,
        stage: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None = None,
        allowed_skill_ids: set[str] | None = None,
    ) -> list[SkillExecutionResult]:
        """Run all deterministic skills registered for a stage (zero token cost)."""
        results: list[SkillExecutionResult] = []
        for skill in self.skills_for_stage(stage, kind=SkillKind.DETERMINISTIC):
            if allowed_skill_ids is not None and skill.id not in allowed_skill_ids:
                continue
            if not skill.entrypoint:
                continue
            results.append(self.run_deterministic_skill(skill.id, payload, context))
        return results
