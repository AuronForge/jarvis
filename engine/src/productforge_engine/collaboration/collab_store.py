"""Per-project collaboration persistence: inline artifact comments, decision votes, and audit log."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from ..models.project import utc_now_iso


class ArtifactComment(BaseModel):
    id: str
    artifact_path: str
    section_ref: str = ""
    author_name: str
    author_email: str
    body: str
    resolved: bool = False
    created_at: str = Field(default_factory=utc_now_iso)


class DecisionVote(BaseModel):
    id: str
    target_id: str  # e.g., "DEC-001" or "gate:discovery" or "war_room:1"
    voter_name: str
    voter_email: str
    vote: str  # approve | concern | reject
    note: str = ""
    created_at: str = Field(default_factory=utc_now_iso)


class AuditEvent(BaseModel):
    id: str
    actor_name: str
    actor_email: str
    actor_role: str
    action: str
    target: str
    detail: str = ""
    created_at: str = Field(default_factory=utc_now_iso)


class CollaborationStore:
    """Stores team comments, decision votes, and audit trail in `.productforge/collaboration.json`."""

    def _path(self, project_dir: Path) -> Path:
        p = project_dir / ".productforge" / "collaboration.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def _load(self, project_dir: Path) -> dict[str, list[dict[str, Any]]]:
        p = self._path(project_dir)
        if not p.exists():
            return {"comments": [], "votes": [], "audit": []}
        raw = json.loads(p.read_text(encoding="utf-8"))
        return {
            "comments": list(raw.get("comments") or []),
            "votes": list(raw.get("votes") or []),
            "audit": list(raw.get("audit") or []),
        }

    def _save(self, project_dir: Path, data: dict[str, list[dict[str, Any]]]) -> None:
        self._path(project_dir).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def list_comments(self, project_dir: Path, artifact_path: str | None = None) -> list[ArtifactComment]:
        data = self._load(project_dir)
        items = [ArtifactComment.model_validate(c) for c in data["comments"]]
        if artifact_path:
            items = [c for c in items if c.artifact_path == artifact_path]
        return items

    def add_comment(
        self,
        project_dir: Path,
        artifact_path: str,
        body: str,
        author_name: str,
        author_email: str,
        section_ref: str = "",
    ) -> ArtifactComment:
        data = self._load(project_dir)
        comment = ArtifactComment(
            id=f"CMT-{len(data['comments']) + 1:03d}",
            artifact_path=artifact_path,
            section_ref=section_ref.strip(),
            author_name=author_name,
            author_email=author_email,
            body=body.strip(),
        )
        data["comments"].append(comment.model_dump())
        self._save(project_dir, data)
        return comment

    def toggle_resolve_comment(self, project_dir: Path, comment_id: str) -> ArtifactComment:
        data = self._load(project_dir)
        for item in data["comments"]:
            if item.get("id") == comment_id:
                item["resolved"] = not bool(item.get("resolved", False))
                self._save(project_dir, data)
                return ArtifactComment.model_validate(item)
        raise FileNotFoundError(f"Comentário '{comment_id}' não encontrado.")

    def list_votes(self, project_dir: Path, target_id: str | None = None) -> list[DecisionVote]:
        data = self._load(project_dir)
        items = [DecisionVote.model_validate(v) for v in data["votes"]]
        if target_id:
            items = [v for v in items if v.target_id == target_id]
        return items

    def cast_vote(
        self,
        project_dir: Path,
        target_id: str,
        vote: str,
        voter_name: str,
        voter_email: str,
        note: str = "",
    ) -> DecisionVote:
        if vote not in ("approve", "concern", "reject"):
            raise ValueError("Voto deve ser 'approve', 'concern' ou 'reject'.")
        data = self._load(project_dir)
        # Update existing vote from same voter on same target if present
        for item in data["votes"]:
            if item.get("target_id") == target_id and item.get("voter_email") == voter_email:
                item["vote"] = vote
                item["note"] = note.strip()
                item["created_at"] = utc_now_iso()
                self._save(project_dir, data)
                return DecisionVote.model_validate(item)

        dv = DecisionVote(
            id=f"VOT-{len(data['votes']) + 1:03d}",
            target_id=target_id,
            voter_name=voter_name,
            voter_email=voter_email,
            vote=vote,
            note=note.strip(),
        )
        data["votes"].append(dv.model_dump())
        self._save(project_dir, data)
        return dv

    def record_audit(
        self,
        project_dir: Path,
        actor_name: str,
        actor_email: str,
        actor_role: str,
        action: str,
        target: str,
        detail: str = "",
    ) -> AuditEvent:
        data = self._load(project_dir)
        ev = AuditEvent(
            id=f"AUD-{len(data['audit']) + 1:04d}",
            actor_name=actor_name,
            actor_email=actor_email,
            actor_role=actor_role,
            action=action,
            target=target,
            detail=detail,
        )
        data["audit"].append(ev.model_dump())
        self._save(project_dir, data)
        return ev

    def list_audit(self, project_dir: Path, limit: int = 50) -> list[AuditEvent]:
        data = self._load(project_dir)
        return [AuditEvent.model_validate(a) for a in reversed(data["audit"][-limit:])]
