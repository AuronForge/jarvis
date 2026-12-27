"""Local-first project storage (structured workspace + SQLite runs, checkpoints & diff snapshots)."""

from __future__ import annotations

import csv
import difflib
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from ..config import EngineSettings, ProjectProviderConfig, load_yaml_config, save_yaml_config
from ..models.project import ArtifactFileInfo, ProjectState, ProjectSummary, utc_now_iso
from ..squad.models import SquadRoster


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = value.strip("-")
    return value or "projeto"


def _classify_file_kind(path: Path) -> str:
    ext = path.suffix.lower()
    mapping = {
        ".md": "markdown",
        ".pdf": "pdf",
        ".docx": "docx",
        ".xlsx": "xlsx",
        ".csv": "csv",
        ".mmd": "mermaid",
        ".sd": "sequencediagram",
        ".html": "html",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".sql": "sql",
        ".json": "json",
        ".zip": "zip",
    }
    return mapping.get(ext, "other")


def _stage_from_relpath(rel_path: str) -> str:
    first = rel_path.split("/", 1)[0]
    if first.startswith("01-"):
        return "discovery"
    if first.startswith("02-business"):
        return "business"
    if first.startswith("02-roadmap") or first.startswith("03-roadmap"):
        return "strategy"
    if first.startswith("04-ux"):
        return "ux"
    if first.startswith("03-backlog") or first.startswith("05-backlog"):
        return "backlog"
    if first.startswith("04-tech") or first.startswith("06-tech"):
        return "architect"
    if first.startswith("07-security"):
        return "security_qa"
    if first.startswith("05-export") or first.startswith("08-export") or first.startswith("09-handoff"):
        return "export"
    return "general"


class ProjectRepository:
    """Manages project workspaces on disk and SQLite runs, checkpoints, and version snapshots."""

    def __init__(self, settings: EngineSettings) -> None:
        self.settings = settings
        self.workspaces_dir = settings.workspaces_dir
        self.workspaces_dir.mkdir(parents=True, exist_ok=True)

    def project_dir(self, project_id: str) -> Path:
        safe_id = slugify(project_id)
        candidate = (self.workspaces_dir / safe_id).resolve()
        root = self.workspaces_dir.resolve()
        if not candidate.is_relative_to(root):
            raise ValueError(f"ID de projeto inválido: {project_id}")
        return candidate

    def _meta_dir(self, project_id: str) -> Path:
        return self.project_dir(project_id) / ".productforge"

    def _state_path(self, project_id: str) -> Path:
        return self._meta_dir(project_id) / "project_state.json"

    def _decisions_path(self, project_id: str) -> Path:
        return self._meta_dir(project_id) / "decision_log.json"

    def _config_path(self, project_id: str) -> Path:
        return self._meta_dir(project_id) / "config.yaml"

    def _db_path(self, project_id: str) -> Path:
        return self._meta_dir(project_id) / "history.db"

    def _ensure_db(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS run_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    stage TEXT NOT NULL,
                    task TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    duration_ms INTEGER NOT NULL,
                    tokens_est INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL,
                    error TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    stage TEXT NOT NULL,
                    step_name TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS artifact_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    relative_path TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    note TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """
            )
            # Backwards-compatible column migration if opening a v0.1 history.db
            cols = {row[1] for row in conn.execute("PRAGMA table_info(run_history)").fetchall()}
            if "tokens_est" not in cols:
                conn.execute("ALTER TABLE run_history ADD COLUMN tokens_est INTEGER NOT NULL DEFAULT 0")
            conn.commit()

    def create_project(
        self,
        name: str,
        idea: str,
        language: str = "pt-BR",
        provider_config: ProjectProviderConfig | None = None,
        squad: SquadRoster | None = None,
    ) -> ProjectState:
        base_slug = slugify(name)
        project_id = base_slug
        counter = 2
        while self.project_dir(project_id).exists():
            project_id = f"{base_slug}-{counter}"
            counter += 1

        pdir = self.project_dir(project_id)
        meta = self._meta_dir(project_id)
        meta.mkdir(parents=True, exist_ok=True)
        for sub in (
            "01-discovery",
            "02-business",
            "03-roadmap-mvp",
            "04-ux/prototypes",
            "05-backlog",
            "06-tech-spec/diagrams",
            "06-tech-spec/json-schemas",
            "07-security-qa",
            "08-export",
        ):
            (pdir / sub).mkdir(parents=True, exist_ok=True)

        self._ensure_db(self._db_path(project_id))

        state = ProjectState.create_new(
            project_id=project_id,
            name=name,
            idea=idea,
            language=language,
            squad=squad,
        )
        self.save_state(state)

        cfg = provider_config or self.settings.default_provider_config()
        save_yaml_config(self._config_path(project_id), cfg)

        briefing = (
            f"# {name} — Briefing Inicial\n\n"
            f"> **ID do Projeto:** `{project_id}`  \n"
            f"> **Criado em:** {state.created_at}\n\n"
            f"## Ideia / Descrição Inicial\n\n{idea.strip()}\n"
        )
        (pdir / "00-briefing.md").write_text(briefing, encoding="utf-8")
        self.save_snapshot(project_id, "00-briefing.md", briefing, note="Briefing inicial")
        return state

    def exists(self, project_id: str) -> bool:
        return self._state_path(project_id).exists()

    def load_state(self, project_id: str) -> ProjectState:
        path = self._state_path(project_id)
        if not path.exists():
            raise FileNotFoundError(f"Projeto '{project_id}' não encontrado.")
        self._ensure_db(self._db_path(project_id))
        state = ProjectState.model_validate_json(path.read_text(encoding="utf-8"))
        state.ensure_all_stages()
        return state

    def save_state(self, state: ProjectState) -> None:
        state.updated_at = utc_now_iso()
        meta = self._meta_dir(state.id)
        meta.mkdir(parents=True, exist_ok=True)
        self._state_path(state.id).write_text(state.model_dump_json(indent=2), encoding="utf-8")
        self._decisions_path(state.id).write_text(
            json.dumps([d.model_dump() for d in state.decision_log], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def load_project_config(self, project_id: str) -> ProjectProviderConfig:
        return load_yaml_config(self._config_path(project_id), self.settings.default_provider_config())

    def save_project_config(self, project_id: str, cfg: ProjectProviderConfig) -> ProjectProviderConfig:
        save_yaml_config(self._config_path(project_id), cfg)
        return cfg

    def list_projects(self) -> list[ProjectSummary]:
        summaries: list[ProjectSummary] = []
        if not self.workspaces_dir.exists():
            return summaries
        for entry in sorted(self.workspaces_dir.iterdir()):
            if not entry.is_dir():
                continue
            state_file = entry / ".productforge" / "project_state.json"
            if not state_file.exists():
                continue
            try:
                state = ProjectState.model_validate_json(state_file.read_text(encoding="utf-8"))
                summaries.append(
                    ProjectSummary(
                        id=state.id,
                        name=state.name,
                        idea_preview=state.idea[:160] + ("..." if len(state.idea) > 160 else ""),
                        current_stage=state.current_stage,
                        stage_statuses={k: v.status for k, v in state.stages.items()},
                        decisions_count=len(state.decision_log),
                        active_agents_count=len(state.squad.active_ai_seats()),
                        updated_at=state.updated_at,
                    )
                )
            except Exception:
                continue
        summaries.sort(key=lambda s: s.updated_at, reverse=True)
        return summaries

    def log_run(
        self,
        project_id: str,
        stage: str,
        task: str,
        provider: str,
        model: str,
        duration_ms: int,
        status: str,
        error: str | None = None,
        tokens_est: int = 0,
    ) -> None:
        db = self._db_path(project_id)
        self._ensure_db(db)
        with sqlite3.connect(db) as conn:
            conn.execute(
                """
                INSERT INTO run_history (stage, task, provider, model, duration_ms, tokens_est, status, error, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (stage, task, provider, model, duration_ms, tokens_est, status, error, utc_now_iso()),
            )
            conn.commit()

    def get_run_history(self, project_id: str, limit: int = 50) -> list[dict[str, Any]]:
        db = self._db_path(project_id)
        if not db.exists():
            return []
        self._ensure_db(db)
        with sqlite3.connect(db) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM run_history ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def save_checkpoint(
        self,
        project_id: str,
        stage: str,
        step_name: str,
        payload: dict[str, Any],
        provider: str,
        model: str,
        status: str = "completed",
    ) -> int:
        db = self._db_path(project_id)
        self._ensure_db(db)
        with sqlite3.connect(db) as conn:
            cur = conn.execute(
                """
                INSERT INTO checkpoints (stage, step_name, payload_json, provider, model, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (stage, step_name, json.dumps(payload, ensure_ascii=False), provider, model, status, utc_now_iso()),
            )
            conn.commit()
            return int(cur.lastrowid or 0)

    def get_latest_checkpoint(self, project_id: str, stage: str, step_name: str) -> dict[str, Any] | None:
        db = self._db_path(project_id)
        if not db.exists():
            return None
        self._ensure_db(db)
        with sqlite3.connect(db) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                """
                SELECT * FROM checkpoints
                WHERE stage = ? AND step_name = ? AND status = 'completed'
                ORDER BY id DESC LIMIT 1
                """,
                (stage, step_name),
            ).fetchone()
            if not row:
                return None
            out = dict(row)
            out["payload"] = json.loads(out.pop("payload_json"))
            return out

    def list_checkpoints(self, project_id: str, limit: int = 30) -> list[dict[str, Any]]:
        db = self._db_path(project_id)
        if not db.exists():
            return []
        self._ensure_db(db)
        with sqlite3.connect(db) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT id, stage, step_name, provider, model, status, created_at FROM checkpoints ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def save_snapshot(self, project_id: str, relative_path: str, content: str, note: str = "") -> int:
        db = self._db_path(project_id)
        self._ensure_db(db)
        rel = relative_path.lstrip("/\\").replace("\\", "/")
        with sqlite3.connect(db) as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(version), 0) FROM artifact_snapshots WHERE relative_path = ?",
                (rel,),
            ).fetchone()
            next_version = int(row[0]) + 1
            conn.execute(
                """
                INSERT INTO artifact_snapshots (relative_path, version, content, note, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (rel, next_version, content, note, utc_now_iso()),
            )
            conn.commit()
            return next_version

    def list_snapshots(self, project_id: str, relative_path: str) -> list[dict[str, Any]]:
        db = self._db_path(project_id)
        if not db.exists():
            return []
        self._ensure_db(db)
        rel = relative_path.lstrip("/\\").replace("\\", "/")
        with sqlite3.connect(db) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT id, relative_path, version, note, created_at FROM artifact_snapshots WHERE relative_path = ? ORDER BY version DESC",
                (rel,),
            ).fetchall()
            return [dict(r) for r in rows]

    def diff_artifact(
        self,
        project_id: str,
        relative_path: str,
        from_version: int | None = None,
        to_version: int | None = None,
    ) -> dict[str, Any]:
        db = self._db_path(project_id)
        rel = relative_path.lstrip("/\\").replace("\\", "/")
        if not db.exists():
            return {"relative_path": rel, "versions": [], "diff": ""}
        self._ensure_db(db)
        with sqlite3.connect(db) as conn:
            conn.row_factory = sqlite3.Row
            snaps = conn.execute(
                "SELECT version, content, note, created_at FROM artifact_snapshots WHERE relative_path = ? ORDER BY version ASC",
                (rel,),
            ).fetchall()
        if len(snaps) < 2:
            return {
                "relative_path": rel,
                "versions": [dict(s) for s in snaps],
                "from_version": snaps[0]["version"] if snaps else None,
                "to_version": snaps[-1]["version"] if snaps else None,
                "diff": "",
            }

        by_ver = {int(s["version"]): s for s in snaps}
        v_to = to_version if (to_version in by_ver) else int(snaps[-1]["version"])
        v_from = from_version if (from_version in by_ver) else int(snaps[-2]["version"])

        diff_lines = list(
            difflib.unified_diff(
                by_ver[v_from]["content"].splitlines(),
                by_ver[v_to]["content"].splitlines(),
                fromfile=f"{rel} (v{v_from})",
                tofile=f"{rel} (v{v_to})",
                lineterm="",
            )
        )
        return {
            "relative_path": rel,
            "from_version": v_from,
            "to_version": v_to,
            "versions": [
                {"version": int(s["version"]), "note": s["note"], "created_at": s["created_at"]}
                for s in snaps
            ],
            "diff": "\n".join(diff_lines),
        }

    def update_artifact_text(
        self,
        project_id: str,
        relative_path: str,
        new_content: str,
        note: str = "Edição inline",
    ) -> dict[str, Any]:
        target = self.resolve_artifact_path(project_id, relative_path)
        if target.suffix.lower() not in (".md", ".mmd", ".sd", ".txt", ".yaml", ".yml", ".json", ".sql", ".html"):
            raise ValueError("Edição inline permitida apenas para artefatos de texto/Markdown/diagramas.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(new_content, encoding="utf-8")
        ver = self.save_snapshot(project_id, relative_path, new_content, note=note)
        return {"relative_path": relative_path, "version": ver, "size_bytes": target.stat().st_size}

    def resolve_artifact_path(self, project_id: str, relative_path: str) -> Path:
        pdir = self.project_dir(project_id).resolve()
        cleaned = relative_path.lstrip("/\\").replace("\\", "/")
        target = (pdir / cleaned).resolve()
        if not target.is_relative_to(pdir) or ".productforge" in target.parts:
            raise ValueError("Caminho de artefato não permitido.")
        return target

    def list_artifacts(self, project_id: str) -> list[ArtifactFileInfo]:
        pdir = self.project_dir(project_id).resolve()
        if not pdir.exists():
            raise FileNotFoundError(f"Projeto '{project_id}' não encontrado.")
        items: list[ArtifactFileInfo] = []
        for path in sorted(pdir.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(pdir).as_posix()
            if rel.startswith(".productforge/"):
                continue
            stat = path.stat()
            items.append(
                ArtifactFileInfo(
                    relative_path=rel,
                    name=path.name,
                    stage=_stage_from_relpath(rel),
                    kind=_classify_file_kind(path),
                    size_bytes=stat.st_size,
                    updated_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                )
            )
        return items

    def preview_spreadsheet(self, project_id: str, relative_path: str, max_rows: int = 100) -> dict[str, Any]:
        path = self.resolve_artifact_path(project_id, relative_path)
        if not path.exists():
            raise FileNotFoundError(f"Artefato '{relative_path}' não encontrado.")

        ext = path.suffix.lower()
        sheets: list[dict[str, Any]] = []
        if ext == ".xlsx":
            wb = load_workbook(path, data_only=False, read_only=True)
            try:
                for sheet_name in wb.sheetnames:
                    ws = wb[sheet_name]
                    rows: list[list[str]] = []
                    for idx, row in enumerate(ws.iter_rows(values_only=True)):
                        if idx >= max_rows:
                            break
                        rows.append(["" if cell is None else str(cell) for cell in row])
                    sheets.append({"name": sheet_name, "rows": rows})
            finally:
                wb.close()
        elif ext == ".csv":
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                rows = [row for idx, row in enumerate(reader) if idx < max_rows]
            sheets.append({"name": path.stem, "rows": rows})
        else:
            raise ValueError("Preview tabular suporta apenas arquivos .xlsx e .csv.")

        return {"relative_path": relative_path, "sheets": sheets}
