"""Squad Roster catalog loader and prompt enrichment for Jarvis."""

from __future__ import annotations

from pathlib import Path

import yaml

from .models import RoleDefinition, SeatMode, SquadRoster, SquadSeat
from .skill_runtime import SkillRegistry


class SquadManager:
    """Manages the 16-role catalog and per-project Hybrid Squad rosters."""

    def __init__(self, skills_dir: Path, skill_registry: SkillRegistry) -> None:
        self.skills_dir = skills_dir
        self.skill_registry = skill_registry
        self._catalog: list[RoleDefinition] = []
        self.reload()

    def reload(self) -> None:
        roles_file = self.skills_dir / "roles.yaml"
        if not roles_file.exists():
            self._catalog = []
            return
        raw = yaml.safe_load(roles_file.read_text(encoding="utf-8")) or {}
        self._catalog = [RoleDefinition.model_validate(item) for item in (raw.get("roles") or [])]

    def list_roles(self) -> list[RoleDefinition]:
        return list(self._catalog)

    def role_map(self) -> dict[str, RoleDefinition]:
        return {r.id: r for r in self._catalog}

    def default_roster(self) -> SquadRoster:
        seats = [
            SquadSeat(
                role_id=r.id,
                name=r.name,
                area=r.area,
                mission=r.mission,
                mode=r.default_mode,
                skills=list(r.default_skills),
            )
            for r in self._catalog
        ]
        return SquadRoster(seats=seats)

    def active_reviewers_for_stage(self, roster: SquadRoster, stage: str) -> list[SquadSeat]:
        """Return active AI/Hybrid seats configured to review the given stage (max 3 for speed/cost)."""
        rmap = self.role_map()
        reviewers: list[SquadSeat] = []
        for seat in roster.active_ai_seats():
            role_def = rmap.get(seat.role_id)
            if role_def and stage in role_def.review_stages:
                reviewers.append(seat)
        # Prioritize Architect, QA, AppSec when available
        priority_order = {"architect": 0, "qa": 1, "appsec": 2, "po": 3, "pm": 4, "designer": 5}
        reviewers.sort(key=lambda s: priority_order.get(s.role_id, 50))
        return reviewers[:3]

    def active_skill_ids(self, roster: SquadRoster) -> set[str]:
        ids: set[str] = set()
        for seat in roster.active_ai_seats():
            ids.update(seat.skills)
        return ids

    def build_squad_prompt_block(self, roster: SquadRoster, stage: str) -> str:
        """Build a concise prompt block describing active Squad seats and loaded AI SKILL.md instructions."""
        rmap = self.role_map()
        active_seats = roster.active_ai_seats()
        human_seats = [s for s in roster.seats if s.mode == SeatMode.HUMAN]

        lines = ["COMPOSIÇÃO DA SQUAD HÍBRIDA ATIVA NESTE PROJETO:"]
        for s in active_seats:
            role_def = rmap.get(s.role_id)
            is_primary = bool(role_def and stage in role_def.primary_stages)
            tag = "LÍDER DA ETAPA" if is_primary else "APOIO"
            lines.append(f"- [{s.mode.value.upper()} | {tag}] {s.name}: {s.mission}")
        for h in human_seats:
            owner = f" ({h.human_owner})" if h.human_owner else ""
            lines.append(f"- [HUMANO{owner}] {h.name}: decisões conduzidas pela pessoa responsável.")

        # Inject instructions from AI skills relevant to this stage
        injected_skills: list[str] = []
        seen: set[str] = set()
        for seat in active_seats:
            for sid in seat.skills:
                if sid in seen:
                    continue
                skill = self.skill_registry.get(sid)
                if skill and skill.instructions and (not skill.stages or stage in skill.stages):
                    seen.add(sid)
                    injected_skills.append(f"### Skill [{skill.id}] — {skill.name}\n{skill.instructions}")

        if injected_skills:
            lines.append("\nSKILLS ATIVAS APLICÁVEIS A ESTA ETAPA:\n" + "\n\n".join(injected_skills))

        return "\n".join(lines)
