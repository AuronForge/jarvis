"""FastAPI REST + SSE server for Jarvis Core Engine."""

from __future__ import annotations

import asyncio
import hmac
import json
import sys
from typing import Any

import uvicorn
from fastapi import FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .. import __version__
from ..collaboration import AuthManager, CollaborationStore
from ..config import EngineSettings, ProjectProviderConfig
from ..context_hub.ingest import ContextHub
from ..integrations.alexandria_bridge import AlexandriaBridge
from ..integrations.minerva_bridge import MinervaBridge
from ..integrations.ultron_bridge import UltronBridge
from ..marketplace import JPackManager
from ..mcp import JarvisMCPServer
from ..memory.lessons import LessonsMemory
from ..models.project import StageName
from ..orchestrator.pipeline import EventBus, PipelineOrchestrator
from ..providers.registry import ProviderRegistry
from ..security import BYOKVault
from ..squad.models import SquadRoster
from ..squad.playbooks import PlaybookRegistry
from ..squad.roster import SquadManager
from ..squad.skill_runtime import SkillRegistry
from ..storage.repository import ProjectRepository


class CreateProjectRequest(BaseModel):
    name: str = Field(min_length=2)
    idea: str = Field(min_length=10)
    language: str = "pt-BR"
    default_provider: str | None = None
    alexandria_kbs: list[str] | None = None
    playbook_id: str | None = None


class AddLessonRequest(BaseModel):
    title: str = Field(min_length=3)
    category: str = "Arquitetura"
    what_happened: str = Field(min_length=5)
    preventive_rule: str = Field(min_length=5)
    tags: list[str] = Field(default_factory=list)
    source_project_id: str = "global"


class ImpactRequest(BaseModel):
    node_id: str | None = None
    change_description: str = ""


class BaselineCreateRequest(BaseModel):
    label: str = Field(min_length=2)
    note: str = ""


class GenerateHandoffRequest(BaseModel):
    target_repo_path: str | None = None


class ExecuteCodingTaskRequest(BaseModel):
    task_id: str
    provider: str = "cli:claude"
    target_repo_path: str | None = None
    test_command: str | None = None
    dry_run: bool = True


class RequestOTPBody(BaseModel):
    email: str = Field(min_length=4)


class VerifyOTPBody(BaseModel):
    email: str = Field(min_length=4)
    code: str = Field(min_length=4)


class UpsertMemberBody(BaseModel):
    email: str = Field(min_length=4)
    name: str = Field(min_length=2)
    role: str = "editor"


class AddCommentBody(BaseModel):
    artifact_path: str
    body: str = Field(min_length=2)
    section_ref: str = ""


class CastVoteBody(BaseModel):
    target_id: str
    vote: str  # approve | concern | reject
    note: str = ""


class SetBYOKKeyBody(BaseModel):
    provider_id: str
    api_key: str = Field(min_length=8)


class ExportJPackBody(BaseModel):
    name: str = Field(min_length=2)
    version: str = "1.0.0"
    author: str = "AuronForge"
    description: str = ""
    skill_ids: list[str] | None = None
    playbook_ids: list[str] | None = None


class ClarifyStageRequest(BaseModel):
    answers: dict[str, str] | None = None
    provider: str | None = None


class RunStageRequest(BaseModel):
    answers: dict[str, str] | None = None
    provider: str | None = None
    resume_from_checkpoint: bool = False


class RefineStageRequest(BaseModel):
    feedback: str = Field(min_length=3)
    provider: str | None = None


class ApproveStageRequest(BaseModel):
    note: str | None = None


class SkipStageRequest(BaseModel):
    reason: str | None = None


class AdvisorRequest(BaseModel):
    question: str = Field(min_length=5)
    stage: str | None = None
    provider: str | None = None


class WarRoomRequest(BaseModel):
    question: str = Field(min_length=5)
    role_ids: list[str] | None = None
    provider: str | None = None


class RecordDecisionRequest(BaseModel):
    title: str = Field(min_length=3)
    context: str = ""
    decision: str = Field(min_length=3)
    rationale: str = ""
    stage: str = "general"
    source: str = "advisor"


class UpdateArtifactTextRequest(BaseModel):
    path: str
    content: str
    note: str = "Edição inline"


class RefineSectionRequest(BaseModel):
    path: str
    selected_text: str = Field(min_length=3)
    instruction: str = Field(min_length=3)
    provider: str | None = None


class PublishMinervaRequest(BaseModel):
    paths: list[str] | None = None


def create_app(settings: EngineSettings | None = None) -> FastAPI:
    cfg = settings or EngineSettings.from_env()
    repo = ProjectRepository(cfg)
    byok_vault = BYOKVault(cfg.workspaces_dir, cfg.master_secret)
    providers = ProviderRegistry(cfg, byok_vault=byok_vault)
    skill_registry = SkillRegistry(cfg.skills_dir)
    squad_manager = SquadManager(cfg.skills_dir, skill_registry)
    playbook_registry = PlaybookRegistry(cfg.playbooks_dir)
    lessons_memory = LessonsMemory(cfg.workspaces_dir)
    auth_manager = AuthManager(
        workspaces_dir=cfg.workspaces_dir,
        master_secret=cfg.master_secret,
        auth_mode=cfg.auth_mode,
        admin_email=cfg.admin_email,
        expose_dev_otp=cfg.expose_dev_otp,
    )
    collab_store = CollaborationStore()
    jpack_manager = JPackManager(cfg.skills_dir, cfg.playbooks_dir, skill_registry, playbook_registry)
    context_hub = ContextHub(cfg, byok_vault=byok_vault)
    ultron = UltronBridge(cfg)
    alexandria = AlexandriaBridge(cfg)
    minerva = MinervaBridge(cfg)
    event_bus = EventBus()

    def _extract_bearer(authorization: str | None) -> str | None:
        if authorization and authorization.lower().startswith("bearer "):
            return authorization[7:].strip()
        return None

    def _actor(authorization: str | None = None, x_jarvis_actor: str | None = None):
        try:
            return auth_manager.resolve_actor(_extract_bearer(authorization), header_actor=x_jarvis_actor)
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc

    orchestrator = PipelineOrchestrator(
        repo=repo,
        providers=providers,
        event_bus=event_bus,
        squad_manager=squad_manager,
        skill_registry=skill_registry,
        playbook_registry=playbook_registry,
        lessons_memory=lessons_memory,
        context_hub=context_hub,
        ultron=ultron,
        alexandria=alexandria,
        minerva=minerva,
    )
    mcp_server = JarvisMCPServer(
        orchestrator=orchestrator,
        repo=repo,
        providers=providers,
        squad_manager=squad_manager,
        skill_registry=skill_registry,
        playbook_registry=playbook_registry,
        lessons_memory=lessons_memory,
        collab_store=collab_store,
        ultron=ultron,
        alexandria=alexandria,
        minerva=minerva,
    )

    api = FastAPI(title="Jarvis Core Engine", version=__version__)
    api.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api.state.settings = cfg
    api.state.repo = repo
    api.state.providers = providers
    api.state.orchestrator = orchestrator
    api.state.event_bus = event_bus
    api.state.skill_registry = skill_registry
    api.state.squad_manager = squad_manager
    api.state.context_hub = context_hub

    @api.get("/api/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "product": "Jarvis",
            "version": __version__,
            "workspaces_dir": str(cfg.workspaces_dir),
            "enable_local_clis": cfg.enable_local_clis,
        }

    @api.get("/api/doctor")
    async def doctor() -> dict[str, Any]:
        statuses = providers.list_statuses()
        bridges = [ultron.status().model_dump(), alexandria.status().model_dump(), minerva.status().model_dump()]
        return {
            "product": "Jarvis",
            "python_version": sys.version.split()[0],
            "workspaces_dir": str(cfg.workspaces_dir),
            "skills_dir": str(cfg.skills_dir),
            "enable_local_clis": cfg.enable_local_clis,
            "default_provider": cfg.default_provider,
            "recommended_provider": providers.first_available(cfg.default_provider),
            "roles_count": len(squad_manager.list_roles()),
            "skills_count": len(skill_registry.list_skills()),
            "playbooks_count": len(playbook_registry.list_playbooks()),
            "lessons_count": len(lessons_memory.list_lessons()),
            "knowledge_bases_count": len(alexandria.list_knowledge_bases()),
            "providers": [s.model_dump() for s in statuses],
            "bridges": bridges,
        }

    @api.get("/api/roles")
    async def list_roles() -> list[dict[str, Any]]:
        return [r.model_dump() for r in squad_manager.list_roles()]

    @api.get("/api/skills")
    async def list_skills() -> list[dict[str, Any]]:
        return [s.model_dump() for s in skill_registry.list_skills()]

    @api.get("/api/knowledge-bases")
    async def list_knowledge_bases() -> list[dict[str, Any]]:
        return [kb.model_dump() for kb in alexandria.list_knowledge_bases()]

    @api.get("/api/playbooks")
    async def list_playbooks() -> list[dict[str, Any]]:
        return [pb.model_dump() for pb in playbook_registry.list_playbooks()]

    @api.get("/api/lessons")
    async def list_lessons() -> list[dict[str, Any]]:
        return [item.model_dump() for item in lessons_memory.list_lessons()]

    @api.post("/api/lessons")
    async def add_lesson(body: AddLessonRequest) -> dict[str, Any]:
        return lessons_memory.add_lesson(
            title=body.title,
            category=body.category,
            what_happened=body.what_happened,
            preventive_rule=body.preventive_rule,
            tags=body.tags,
            source_project_id=body.source_project_id,
        ).model_dump()

    @api.delete("/api/lessons/{lesson_id}")
    async def delete_lesson(lesson_id: str) -> dict[str, Any]:
        if not lessons_memory.delete_lesson(lesson_id):
            raise HTTPException(status_code=404, detail=f"Lição '{lesson_id}' não encontrada.")
        return {"deleted": lesson_id}

    @api.get("/api/projects")
    async def list_projects() -> list[dict[str, Any]]:
        return [p.model_dump() for p in repo.list_projects()]

    @api.post("/api/projects")
    async def create_project(body: CreateProjectRequest) -> dict[str, Any]:
        try:
            state = orchestrator.create_project(
                name=body.name,
                idea=body.idea,
                language=body.language,
                default_provider=body.default_provider,
                alexandria_kbs=body.alexandria_kbs,
                playbook_id=body.playbook_id,
            )
            return state.model_dump()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}")
    async def get_project(project_id: str) -> dict[str, Any]:
        try:
            state = repo.load_state(project_id)
            if not state.squad.seats:
                state.squad = squad_manager.default_roster()
                repo.save_state(state)
            return {
                "state": state.model_dump(),
                "config": repo.load_project_config(project_id).model_dump(),
                "artifacts": [a.model_dump() for a in repo.list_artifacts(project_id)],
                "sources": [s.model_dump() for s in context_hub.list_sources(repo.project_dir(project_id))],
                "checkpoints": repo.list_checkpoints(project_id, limit=30),
                "run_history": repo.get_run_history(project_id, limit=30),
            }
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/squad")
    async def get_squad(project_id: str) -> dict[str, Any]:
        try:
            state = repo.load_state(project_id)
            if not state.squad.seats:
                state.squad = squad_manager.default_roster()
            return state.squad.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.put("/api/projects/{project_id}/squad")
    async def update_squad(project_id: str, body: SquadRoster) -> dict[str, Any]:
        try:
            state = orchestrator.update_squad(project_id, body)
            return state.squad.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/sources")
    async def list_sources(project_id: str) -> list[dict[str, Any]]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        return [s.model_dump() for s in context_hub.list_sources(repo.project_dir(project_id))]

    @api.post("/api/projects/{project_id}/sources")
    async def upload_source(
        project_id: str,
        file: UploadFile = File(...),
        notes: str = Form(default=""),
    ) -> dict[str, Any]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        data = await file.read()
        doc = await context_hub.ingest_bytes(
            project_dir=repo.project_dir(project_id),
            filename=file.filename or "anexo.txt",
            content=data,
            user_notes=notes,
        )
        return doc.model_dump()

    @api.delete("/api/projects/{project_id}/sources/{source_id}")
    async def delete_source(project_id: str, source_id: str) -> dict[str, Any]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        ok = context_hub.delete_source(repo.project_dir(project_id), source_id)
        if not ok:
            raise HTTPException(status_code=404, detail=f"Fonte '{source_id}' não encontrada.")
        return {"deleted": source_id}

    @api.get("/api/projects/{project_id}/config")
    async def get_project_config(project_id: str) -> dict[str, Any]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        return repo.load_project_config(project_id).model_dump()

    @api.put("/api/projects/{project_id}/config")
    async def update_project_config(project_id: str, body: ProjectProviderConfig) -> dict[str, Any]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        saved = repo.save_project_config(project_id, body)
        return saved.model_dump()

    @api.get("/api/projects/{project_id}/checkpoints")
    async def list_checkpoints(project_id: str) -> list[dict[str, Any]]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        return repo.list_checkpoints(project_id)

    @api.post("/api/projects/{project_id}/stages/{stage}/clarify")
    async def clarify_stage(project_id: str, stage: StageName, body: ClarifyStageRequest | None = None) -> dict[str, Any]:
        try:
            state = await orchestrator.clarify_stage(
                project_id=project_id,
                stage=stage,
                answers=body.answers if body else None,
                provider_override=body.provider if body else None,
            )
            return state.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/stages/{stage}/run")
    async def run_stage(project_id: str, stage: StageName, body: RunStageRequest | None = None) -> dict[str, Any]:
        try:
            state = await orchestrator.run_stage(
                project_id=project_id,
                stage=stage,
                answers=body.answers if body else None,
                provider_override=body.provider if body else None,
                resume_from_checkpoint=body.resume_from_checkpoint if body else False,
            )
            return state.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/stages/{stage}/refine")
    async def refine_stage(project_id: str, stage: StageName, body: RefineStageRequest) -> dict[str, Any]:
        try:
            state = await orchestrator.refine_stage(
                project_id=project_id,
                stage=stage,
                feedback=body.feedback,
                provider_override=body.provider,
            )
            return state.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/stages/{stage}/approve")
    async def approve_stage(
        project_id: str,
        stage: StageName,
        body: ApproveStageRequest | None = None,
        authorization: str | None = Header(default=None),
        x_jarvis_actor: str | None = Header(default=None),
    ) -> dict[str, Any]:
        actor = _actor(authorization, x_jarvis_actor)
        try:
            state = await orchestrator.approve_stage(
                project_id=project_id,
                stage=stage,
                note=body.note if body else None,
            )
            collab_store.record_audit(
                repo.project_dir(project_id),
                actor.name,
                actor.email,
                actor.role,
                "approve_gate",
                stage.value,
                body.note if body and body.note else "",
            )
            return state.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/stages/{stage}/skip")
    async def skip_stage(project_id: str, stage: StageName, body: SkipStageRequest | None = None) -> dict[str, Any]:
        try:
            state = await orchestrator.skip_stage(
                project_id=project_id,
                stage=stage,
                reason=body.reason if body else None,
            )
            return state.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/war-room")
    async def summon_war_room(project_id: str, body: WarRoomRequest) -> dict[str, Any]:
        try:
            res = await orchestrator.summon_war_room(
                project_id=project_id,
                question=body.question,
                role_ids=body.role_ids,
                provider_override=body.provider,
            )
            return res.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/advisor")
    async def ask_advisor(project_id: str, body: AdvisorRequest) -> dict[str, Any]:
        try:
            advice = await orchestrator.ask_advisor(
                project_id=project_id,
                question=body.question,
                stage=body.stage,
                provider_override=body.provider,
            )
            return advice.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/decisions")
    async def record_decision(project_id: str, body: RecordDecisionRequest) -> dict[str, Any]:
        try:
            entry = await orchestrator.record_decision(
                project_id=project_id,
                title=body.title,
                context=body.context,
                decision=body.decision,
                rationale=body.rationale,
                stage=body.stage,
                source=body.source,
            )
            return entry.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/export")
    async def export_project(project_id: str) -> dict[str, Any]:
        try:
            state = await orchestrator.export_all(project_id)
            return {
                "state": state.model_dump(),
                "artifacts": [a.model_dump() for a in repo.list_artifacts(project_id)],
            }
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/publish/minerva")
    async def publish_minerva(project_id: str, body: PublishMinervaRequest | None = None) -> dict[str, Any]:
        try:
            result = await orchestrator.publish_to_minerva(project_id, relative_paths=body.paths if body else None)
            return result.model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/traceability")
    async def get_traceability(project_id: str) -> dict[str, Any]:
        try:
            return orchestrator.get_traceability(project_id).model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/impact")
    async def analyze_impact(project_id: str, body: ImpactRequest) -> dict[str, Any]:
        try:
            return orchestrator.analyze_impact(
                project_id,
                node_id=body.node_id,
                change_description=body.change_description,
            ).model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/baselines")
    async def get_baselines(project_id: str) -> list[dict[str, Any]]:
        try:
            return [b.model_dump() for b in orchestrator.get_baselines(project_id)]
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/baselines")
    async def save_baseline(project_id: str, body: BaselineCreateRequest) -> dict[str, Any]:
        try:
            return orchestrator.save_baseline(project_id, label=body.label, note=body.note).model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/baselines/compare")
    async def compare_project_baselines(
        project_id: str,
        from_label: str = Query(...),
        to_label: str = Query(...),
    ) -> dict[str, Any]:
        try:
            return orchestrator.compare_project_baselines(project_id, from_label, to_label).model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/handoff")
    async def get_handoff(project_id: str) -> dict[str, Any]:
        try:
            manifest = orchestrator.get_handoff(project_id)
            return manifest.model_dump() if manifest else {"generated": False, "tasks": [], "files": []}
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/handoff/generate")
    async def generate_handoff(project_id: str, body: GenerateHandoffRequest | None = None) -> dict[str, Any]:
        try:
            return orchestrator.build_handoff(
                project_id,
                target_repo_path=body.target_repo_path if body else None,
            ).model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/handoff/execute-task")
    async def execute_handoff_task(project_id: str, body: ExecuteCodingTaskRequest) -> dict[str, Any]:
        try:
            return (
                await orchestrator.run_coding_task(
                    project_id=project_id,
                    task_id=body.task_id,
                    provider_id=body.provider,
                    target_repo_path=body.target_repo_path,
                    test_command=body.test_command,
                    dry_run=body.dry_run,
                )
            ).model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # --- Onda 4: Auth (OTP), Team, Comments, Decision Votes, Audit, BYOK & .jpack Marketplace ---
    @api.get("/api/auth/me")
    async def auth_me(
        authorization: str | None = Header(default=None),
        x_jarvis_actor: str | None = Header(default=None),
    ) -> dict[str, Any]:
        actor = _actor(authorization, x_jarvis_actor)
        return {"auth_mode": cfg.auth_mode, "user": actor.model_dump()}

    @api.post("/api/auth/request-otp")
    async def request_otp(body: RequestOTPBody) -> dict[str, Any]:
        return auth_manager.request_otp(body.email).model_dump()

    @api.post("/api/auth/verify-otp")
    async def verify_otp(body: VerifyOTPBody) -> dict[str, Any]:
        try:
            return auth_manager.verify_otp(body.email, body.code).model_dump()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/team/members")
    async def list_team_members() -> list[dict[str, Any]]:
        return [u.model_dump() for u in auth_manager.list_users()]

    @api.post("/api/team/members")
    async def upsert_team_member(body: UpsertMemberBody) -> dict[str, Any]:
        return auth_manager.upsert_member(body.email, body.name, body.role).model_dump()

    @api.get("/api/projects/{project_id}/comments")
    async def list_comments(project_id: str, artifact_path: str | None = Query(default=None)) -> list[dict[str, Any]]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        return [c.model_dump() for c in collab_store.list_comments(repo.project_dir(project_id), artifact_path)]

    @api.post("/api/projects/{project_id}/comments")
    async def add_comment(
        project_id: str,
        body: AddCommentBody,
        authorization: str | None = Header(default=None),
        x_jarvis_actor: str | None = Header(default=None),
    ) -> dict[str, Any]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        actor = _actor(authorization, x_jarvis_actor)
        cmt = collab_store.add_comment(
            repo.project_dir(project_id),
            artifact_path=body.artifact_path,
            body=body.body,
            author_name=actor.name,
            author_email=actor.email,
            section_ref=body.section_ref,
        )
        collab_store.record_audit(repo.project_dir(project_id), actor.name, actor.email, actor.role, "comment", body.artifact_path, body.body[:80])
        return cmt.model_dump()

    @api.post("/api/projects/{project_id}/comments/{comment_id}/resolve")
    async def resolve_comment(project_id: str, comment_id: str) -> dict[str, Any]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        try:
            return collab_store.toggle_resolve_comment(repo.project_dir(project_id), comment_id).model_dump()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/votes")
    async def list_votes(project_id: str, target_id: str | None = Query(default=None)) -> list[dict[str, Any]]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        return [v.model_dump() for v in collab_store.list_votes(repo.project_dir(project_id), target_id)]

    @api.post("/api/projects/{project_id}/votes")
    async def cast_vote(
        project_id: str,
        body: CastVoteBody,
        authorization: str | None = Header(default=None),
        x_jarvis_actor: str | None = Header(default=None),
    ) -> dict[str, Any]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        actor = _actor(authorization, x_jarvis_actor)
        try:
            vote = collab_store.cast_vote(
                repo.project_dir(project_id),
                target_id=body.target_id,
                vote=body.vote,
                voter_name=actor.name,
                voter_email=actor.email,
                note=body.note,
            )
            collab_store.record_audit(repo.project_dir(project_id), actor.name, actor.email, actor.role, f"vote:{body.vote}", body.target_id, body.note)
            return vote.model_dump()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/audit")
    async def list_audit(project_id: str) -> list[dict[str, Any]]:
        if not repo.exists(project_id):
            raise HTTPException(status_code=404, detail=f"Projeto '{project_id}' não encontrado.")
        return [e.model_dump() for e in collab_store.list_audit(repo.project_dir(project_id))]

    @api.get("/api/byok/keys")
    async def list_byok_keys() -> list[dict[str, Any]]:
        return [k.model_dump() for k in byok_vault.list_masked_keys()]

    @api.put("/api/byok/keys")
    async def set_byok_key(
        body: SetBYOKKeyBody,
        authorization: str | None = Header(default=None),
        x_jarvis_actor: str | None = Header(default=None),
    ) -> dict[str, Any]:
        actor = _actor(authorization, x_jarvis_actor)
        try:
            info = byok_vault.set_key(body.provider_id, body.api_key, owner_email=actor.email)
            providers.refresh_api_keys()
            return info.model_dump()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.delete("/api/byok/keys/{provider_id}")
    async def delete_byok_key(provider_id: str) -> dict[str, Any]:
        ok = byok_vault.delete_key(provider_id)
        providers.refresh_api_keys()
        if not ok:
            raise HTTPException(status_code=404, detail=f"Chave BYOK '{provider_id}' não encontrada.")
        return {"deleted": provider_id}

    @api.post("/api/marketplace/export")
    async def export_jpack(body: ExportJPackBody) -> Response:
        filename, data, _ = jpack_manager.export_pack_bytes(
            name=body.name,
            skill_ids=body.skill_ids,
            playbook_ids=body.playbook_ids,
            author=body.author,
            description=body.description,
            version=body.version,
        )
        return Response(
            content=data,
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @api.post("/api/marketplace/import")
    async def import_jpack(
        file: UploadFile = File(...),
        allow_deterministic_code: bool = Form(default=False),
    ) -> dict[str, Any]:
        raw = await file.read()
        try:
            return jpack_manager.import_pack_bytes(raw, allow_deterministic_code=allow_deterministic_code).model_dump()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # --- Hybrid MCP Remote Endpoint (Streamable HTTP / JSON-RPC 2.0) ---
    def _enforce_mcp_auth(authorization: str | None, x_api_key: str | None) -> None:
        if cfg.auth_mode != "otp" and not cfg.mcp_api_key:
            return
        bearer = _extract_bearer(authorization)
        candidate_key = x_api_key.strip() if x_api_key else bearer
        if cfg.mcp_api_key and candidate_key and hmac.compare_digest(candidate_key, cfg.mcp_api_key):
            return
        if cfg.auth_mode == "otp" and bearer:
            _actor(authorization)
            return
        raise HTTPException(
            status_code=401,
            detail="Autenticação obrigatória no MCP. Envie Authorization: Bearer <token> ou X-API-Key.",
        )

    @api.get("/api/mcp")
    async def mcp_info() -> dict[str, Any]:
        return {
            "name": "jarvis",
            "version": __version__,
            "transport": "streamable-http",
            "auth_required": bool(cfg.auth_mode == "otp" or cfg.mcp_api_key),
            "tools_count": len(mcp_server.tool_definitions()),
            "resources_count": len(mcp_server.resource_definitions()),
            "tools": [t["name"] for t in mcp_server.tool_definitions()],
            "resources": [r["uri"] for r in mcp_server.resource_definitions()],
        }

    @api.post("/api/mcp")
    @api.post("/api/jsonrpc")
    async def mcp_rpc(
        body: dict[str, Any],
        authorization: str | None = Header(default=None),
        x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    ) -> Response:
        _enforce_mcp_auth(authorization, x_api_key)
        reply = await mcp_server.handle_jsonrpc(body)
        if reply is None:
            return Response(status_code=202)
        return JSONResponse(content=reply)

    @api.get("/api/projects/{project_id}/artifacts")
    async def list_artifacts(project_id: str) -> list[dict[str, Any]]:
        try:
            return [a.model_dump() for a in repo.list_artifacts(project_id)]
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/artifacts/content")
    async def read_artifact_text(project_id: str, path: str = Query(...)) -> dict[str, Any]:
        try:
            target = repo.resolve_artifact_path(project_id, path)
            if not target.exists():
                raise HTTPException(status_code=404, detail="Artefato não encontrado.")
            content = target.read_text(encoding="utf-8", errors="replace")
            snapshots = repo.list_snapshots(project_id, path)
            return {"relative_path": path, "content": content, "snapshots": snapshots}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.put("/api/projects/{project_id}/artifacts/content")
    async def update_artifact_text(project_id: str, body: UpdateArtifactTextRequest) -> dict[str, Any]:
        try:
            return repo.update_artifact_text(project_id, body.path, body.content, note=body.note)
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/api/projects/{project_id}/artifacts/refine-section")
    async def refine_artifact_section(project_id: str, body: RefineSectionRequest) -> dict[str, Any]:
        try:
            return await orchestrator.refine_artifact_section(
                project_id=project_id,
                relative_path=body.path,
                selected_text=body.selected_text,
                instruction=body.instruction,
                provider_override=body.provider,
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/artifacts/diff")
    async def diff_artifact(
        project_id: str,
        path: str = Query(...),
        from_version: int | None = Query(default=None),
        to_version: int | None = Query(default=None),
    ) -> dict[str, Any]:
        try:
            return repo.diff_artifact(project_id, path, from_version=from_version, to_version=to_version)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/artifacts/table")
    async def read_artifact_table(project_id: str, path: str = Query(...)) -> dict[str, Any]:
        try:
            return repo.preview_spreadsheet(project_id, path)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/artifacts/download")
    async def download_artifact(project_id: str, path: str = Query(...)) -> FileResponse:
        try:
            target = repo.resolve_artifact_path(project_id, path)
            if not target.exists():
                raise HTTPException(status_code=404, detail="Artefato não encontrado.")
            return FileResponse(path=target, filename=target.name)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/api/projects/{project_id}/events")
    async def project_events(project_id: str) -> StreamingResponse:
        async def stream():
            yield f"data: {json.dumps({'type': 'connected', 'project_id': project_id})}\n\n"
            async for event in event_bus.subscribe(project_id):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0)

        return StreamingResponse(stream(), media_type="text/event-stream")

    if cfg.web_dist_dir and cfg.web_dist_dir.exists():
        assets_dir = cfg.web_dist_dir / "assets"
        if assets_dir.exists():
            api.mount("/assets", StaticFiles(directory=str(assets_dir)), name="web-assets")
        brand_dir = cfg.web_dist_dir / "brand"
        if brand_dir.exists():
            api.mount("/brand", StaticFiles(directory=str(brand_dir)), name="web-brand")
        index_html = cfg.web_dist_dir / "index.html"

        @api.get("/", include_in_schema=False)
        async def serve_spa_root():
            return FileResponse(index_html)

    return api


app = create_app()


def main() -> None:
    cfg = EngineSettings.from_env()
    uvicorn.run("productforge_engine.api.app:app", host=cfg.host, port=cfg.port, reload=False)


if __name__ == "__main__":
    main()
