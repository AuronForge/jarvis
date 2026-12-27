"""Playbook catalog loader applying pre-configured Hybrid Squads per product type."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from .models import SeatMode, SquadRoster


class PlaybookDefinition(BaseModel):
    id: str
    name: str
    description: str
    recommended_skip_stages: list[str] = Field(default_factory=list)
    discovery_hints: list[str] = Field(default_factory=list)
    seat_modes: dict[str, SeatMode] = Field(default_factory=dict)


class PlaybookRegistry:
    """Loads versionable YAML squad playbooks from `playbooks/`."""

    def __init__(self, playbooks_dir: Path) -> None:
        self.playbooks_dir = playbooks_dir
        self._playbooks: dict[str, PlaybookDefinition] = {}
        self.reload()

    def reload(self) -> None:
        self._playbooks.clear()
        if not self.playbooks_dir.exists():
            return
        for path in sorted(self.playbooks_dir.glob("*.yaml")):
            try:
                raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
                pb = PlaybookDefinition.model_validate(raw)
                self._playbooks[pb.id] = pb
            except Exception:
                continue

    def list_playbooks(self) -> list[PlaybookDefinition]:
        return list(self._playbooks.values())

    def get(self, playbook_id: str) -> PlaybookDefinition | None:
        return self._playbooks.get(playbook_id)

    def apply_to_roster(self, playbook_id: str, roster: SquadRoster) -> tuple[PlaybookDefinition, SquadRoster]:
        pb = self._playbooks.get(playbook_id)
        if not pb:
            raise ValueError(f"Playbook '{playbook_id}' não encontrado.")
        updated_seats = []
        for seat in roster.seats:
            new_mode = pb.seat_modes.get(seat.role_id, seat.mode)
            updated_seats.append(seat.model_copy(update={"mode": new_mode}))
        return pb, SquadRoster(seats=updated_seats)
