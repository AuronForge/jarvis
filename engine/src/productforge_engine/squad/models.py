"""Domain models for Jarvis Hybrid Squads and Skills."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SeatMode(str, Enum):
    AGENT = "agent"
    HYBRID = "hybrid"
    HUMAN = "human"
    OFF = "off"


class SkillKind(str, Enum):
    AI = "ai"
    DETERMINISTIC = "deterministic"
    HYBRID = "hybrid"


class RoleDefinition(BaseModel):
    id: str
    name: str
    area: str
    mission: str
    default_mode: SeatMode = SeatMode.AGENT
    primary_stages: list[str] = Field(default_factory=list)
    review_stages: list[str] = Field(default_factory=list)
    default_skills: list[str] = Field(default_factory=list)


class SkillDefinition(BaseModel):
    id: str
    name: str
    kind: SkillKind = SkillKind.AI
    roles: list[str] = Field(default_factory=list)
    stages: list[str] = Field(default_factory=list)
    description: str = ""
    instructions: str = ""
    entrypoint: str | None = None
    source_path: str = ""


class SkillExecutionResult(BaseModel):
    skill_id: str
    skill_name: str
    kind: SkillKind
    passed: bool
    score: int = 100
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)


class SquadSeat(BaseModel):
    role_id: str
    name: str
    area: str
    mission: str
    mode: SeatMode = SeatMode.AGENT
    human_owner: str | None = None
    provider_override: str | None = None
    skills: list[str] = Field(default_factory=list)


class SquadRoster(BaseModel):
    seats: list[SquadSeat] = Field(default_factory=list)

    def seat_map(self) -> dict[str, SquadSeat]:
        return {s.role_id: s for s in self.seats}

    def active_ai_seats(self) -> list[SquadSeat]:
        return [s for s in self.seats if s.mode in (SeatMode.AGENT, SeatMode.HYBRID)]
