"""Project state, 8-stage modular machine, Squad Roster, and Decision Log models."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from ..squad.models import SquadRoster


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class StageName(str, Enum):
    DISCOVERY = "discovery"
    BUSINESS = "business"
    STRATEGY = "strategy"
    UX = "ux"
    BACKLOG = "backlog"
    ARCHITECT = "architect"
    SECURITY_QA = "security_qa"
    EXPORT = "export"


STAGE_ORDER: list[StageName] = [
    StageName.DISCOVERY,
    StageName.BUSINESS,
    StageName.STRATEGY,
    StageName.UX,
    StageName.BACKLOG,
    StageName.ARCHITECT,
    StageName.SECURITY_QA,
    StageName.EXPORT,
]

OPTIONAL_STAGES: set[StageName] = {
    StageName.BUSINESS,
    StageName.UX,
    StageName.SECURITY_QA,
}


class StageStatus(str, Enum):
    LOCKED = "locked"
    PENDING = "pending"
    RUNNING = "running"
    AWAITING_CLARIFICATION = "awaiting_clarification"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    SKIPPED = "skipped"
    FAILED = "failed"


class DecisionLogEntry(BaseModel):
    id: str
    title: str
    context: str
    decision: str
    rationale: str
    stage: str = "general"
    source: str = "gate"  # "gate" | "advisor" | "war_room" | "manual"
    created_at: str = Field(default_factory=utc_now_iso)


class ClarificationQA(BaseModel):
    id: str
    question: str
    why_it_matters: str = ""
    dimension: str = "general"
    round_number: int = 1
    suggested_options: list[str] = Field(default_factory=list)
    answer: str | None = None


class StageRecord(BaseModel):
    stage: StageName
    status: StageStatus = StageStatus.LOCKED
    version: int = 0
    provider_used: str | None = None
    model_used: str | None = None
    clarification_round: int = 0
    clarifications: list[ClarificationQA] = Field(default_factory=list)
    discovery_radar: dict[str, Any] | None = None
    draft_output: dict[str, Any] | None = None
    approved_output: dict[str, Any] | None = None
    cross_reviews: list[dict[str, Any]] = Field(default_factory=list)
    deterministic_checks: list[dict[str, Any]] = Field(default_factory=list)
    quality_score: int | None = None
    artifacts: list[str] = Field(default_factory=list)
    last_feedback: str | None = None
    last_error: str | None = None
    updated_at: str = Field(default_factory=utc_now_iso)


class ArtifactFileInfo(BaseModel):
    relative_path: str
    name: str
    stage: str
    kind: str  # markdown | pdf | docx | xlsx | csv | mermaid | sequencediagram | html | yaml | sql | json | zip | other
    size_bytes: int
    updated_at: str


class ProjectState(BaseModel):
    id: str
    name: str
    idea: str
    language: str = "pt-BR"
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)
    current_stage: StageName = StageName.DISCOVERY
    squad: SquadRoster = Field(default_factory=SquadRoster)
    stages: dict[str, StageRecord] = Field(default_factory=dict)
    decision_log: list[DecisionLogEntry] = Field(default_factory=list)
    advisor_history: list[dict[str, Any]] = Field(default_factory=list)
    war_room_history: list[dict[str, Any]] = Field(default_factory=list)
    total_tokens_est: int = 0

    def ensure_all_stages(self) -> None:
        """Backfill any newly introduced Onda 2 stages cleanly on existing projects."""
        for idx, stage in enumerate(STAGE_ORDER):
            if stage.value not in self.stages:
                prev_done = idx == 0 or self.stages[STAGE_ORDER[idx - 1].value].status in (
                    StageStatus.APPROVED,
                    StageStatus.SKIPPED,
                )
                self.stages[stage.value] = StageRecord(
                    stage=stage,
                    status=StageStatus.PENDING if prev_done else StageStatus.LOCKED,
                )

    @classmethod
    def create_new(
        cls,
        project_id: str,
        name: str,
        idea: str,
        language: str = "pt-BR",
        squad: SquadRoster | None = None,
    ) -> "ProjectState":
        stages: dict[str, StageRecord] = {}
        for idx, stage in enumerate(STAGE_ORDER):
            stages[stage.value] = StageRecord(
                stage=stage,
                status=StageStatus.PENDING if idx == 0 else StageStatus.LOCKED,
            )
        return cls(
            id=project_id,
            name=name,
            idea=idea,
            language=language,
            current_stage=StageName.DISCOVERY,
            squad=squad or SquadRoster(),
            stages=stages,
        )


class ProjectSummary(BaseModel):
    id: str
    name: str
    idea_preview: str
    current_stage: StageName
    stage_statuses: dict[str, StageStatus]
    decisions_count: int
    active_agents_count: int = 0
    updated_at: str
