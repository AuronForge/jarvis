"""Jarvis Core Pipeline Orchestrator: Squad Roster, Discovery Radar, War Room Cross-Review, Checkpoints & Bridges."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any, AsyncIterator

from pydantic import BaseModel

from ..config import ProjectProviderConfig
from ..context_hub.ingest import ContextHub
from ..exporters.bundler import export_project_bundle, export_stage_artifacts
from ..governance.traceability import (
    BaselineComparison,
    BaselineSummary,
    ImpactAnalysisResult,
    TraceabilityGraph,
    build_traceability_graph,
    compare_baselines,
    compute_deterministic_impact,
    create_baseline,
    list_baselines,
)
from ..handoff.coding_orchestrator import CodingTaskExecutionResult, execute_coding_task
from ..handoff.generator import HandoffManifest, generate_dev_handoff, load_handoff_manifest
from ..integrations.alexandria_bridge import AlexandriaBridge
from ..integrations.minerva_bridge import MinervaBridge, MinervaPublishResult
from ..integrations.ultron_bridge import UltronBridge
from ..memory.lessons import LessonsMemory
from ..models.artifacts import (
    AdvisorOutput,
    BacklogOutput,
    BusinessFinOpsOutput,
    ClarificationOutput,
    CrossReviewFeedback,
    DiscoveryOutput,
    DiscoveryRadarOutput,
    SectionRefineOutput,
    SecurityQAOutput,
    StrategyOutput,
    TechSpecOutput,
    UXPrototypeOutput,
    WarRoomResponse,
)
from ..models.project import (
    OPTIONAL_STAGES,
    STAGE_ORDER,
    ClarificationQA,
    DecisionLogEntry,
    ProjectState,
    StageName,
    StageStatus,
    utc_now_iso,
)
from ..providers.base import LLMRequest
from ..providers.registry import ProviderRegistry
from ..squad.models import SquadRoster
from ..squad.playbooks import PlaybookRegistry
from ..squad.roster import SquadManager
from ..squad.skill_runtime import SkillRegistry
from ..storage.repository import ProjectRepository
from .prompts import (
    build_advisor_prompts,
    build_clarify_prompts,
    build_cross_review_prompts,
    build_discovery_radar_prompts,
    build_section_refine_prompts,
    build_stage_prompts,
    build_war_room_prompts,
)
from .validator import generate_structured

STAGE_SCHEMA_MAP: dict[StageName, type[BaseModel]] = {
    StageName.DISCOVERY: DiscoveryOutput,
    StageName.BUSINESS: BusinessFinOpsOutput,
    StageName.STRATEGY: StrategyOutput,
    StageName.UX: UXPrototypeOutput,
    StageName.BACKLOG: BacklogOutput,
    StageName.ARCHITECT: TechSpecOutput,
    StageName.SECURITY_QA: SecurityQAOutput,
}


def _estimate_tokens(resp_usage: dict[str, Any] | None, fallback_text: str) -> int:
    if isinstance(resp_usage, dict):
        for key in ("total_tokens", "totalTokenCount"):
            if key in resp_usage and isinstance(resp_usage[key], (int, float)):
                return int(resp_usage[key])
        inp = resp_usage.get("input_tokens") or resp_usage.get("prompt_tokens") or 0
        out = resp_usage.get("output_tokens") or resp_usage.get("completion_tokens") or 0
        if inp or out:
            return int(inp) + int(out)
    return max(1, len(fallback_text) // 4)


class EventBus:
    """In-memory pub/sub event bus powering live War Room SSE streams."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[dict[str, Any]]]] = defaultdict(set)

    async def publish(self, project_id: str, event_type: str, data: dict[str, Any]) -> None:
        payload = {"type": event_type, "timestamp": utc_now_iso(), **data}
        for queue in list(self._subscribers.get(project_id, ())):
            try:
                queue.put_nowait(payload)
            except asyncio.QueueFull:
                pass

    async def subscribe(self, project_id: str) -> AsyncIterator[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=200)
        self._subscribers[project_id].add(queue)
        try:
            while True:
                event = await queue.get()
                yield event
        finally:
            self._subscribers[project_id].discard(queue)


class PipelineOrchestrator:
    """Coordinates Jarvis Hybrid Squad ceremonies, skills, checkpoints, and AuronForge bridges."""

    def __init__(
        self,
        repo: ProjectRepository,
        providers: ProviderRegistry,
        event_bus: EventBus,
        squad_manager: SquadManager,
        skill_registry: SkillRegistry,
        playbook_registry: PlaybookRegistry,
        lessons_memory: LessonsMemory,
        context_hub: ContextHub,
        ultron: UltronBridge,
        alexandria: AlexandriaBridge,
        minerva: MinervaBridge,
    ) -> None:
        self.repo = repo
        self.providers = providers
        self.event_bus = event_bus
        self.squad_manager = squad_manager
        self.skill_registry = skill_registry
        self.playbook_registry = playbook_registry
        self.lessons_memory = lessons_memory
        self.context_hub = context_hub
        self.ultron = ultron
        self.alexandria = alexandria
        self.minerva = minerva

    def _resolve_providers(
        self,
        project_id: str,
        stage_key: str,
        provider_override: str | None = None,
        role: str | None = None,
    ):
        cfg: ProjectProviderConfig = self.repo.load_project_config(project_id)
        chosen_id = provider_override or cfg.resolve_provider(stage_key, role=role)
        provider = self.providers.get(chosen_id)
        if not provider.status().available:
            if cfg.fallback_provider:
                fb = self.providers.get(cfg.fallback_provider)
                if fb.status().available:
                    return fb, None, cfg.resolve_model(fb.provider_id)
            raise RuntimeError(
                f"Provedor '{chosen_id}' indisponível ({provider.status().detail}). "
                "Execute `jarvis doctor` ou escolha outro provedor."
            )

        fallback_provider = None
        if cfg.fallback_provider and cfg.fallback_provider != chosen_id:
            try:
                fb = self.providers.get(cfg.fallback_provider)
                if fb.status().available:
                    fallback_provider = fb
            except Exception:
                pass

        return provider, fallback_provider, cfg.resolve_model(chosen_id)

    def _ensure_squad(self, state: ProjectState) -> SquadRoster:
        if not state.squad.seats:
            state.squad = self.squad_manager.default_roster()
        return state.squad

    def _context_blocks(self, project_id: str, state: ProjectState, stage: str) -> tuple[str, str, str]:
        squad = self._ensure_squad(state)
        squad_block = self.squad_manager.build_squad_prompt_block(squad, stage)
        sources_block = self.context_hub.format_for_prompt(self.repo.project_dir(project_id))
        cfg = self.repo.load_project_config(project_id)
        kb_parts = [
            self.alexandria.build_kb_prompt_block(cfg.alexandria_kbs),
            self.lessons_memory.format_for_prompt(),
        ]
        kb_block = "\n\n".join(p for p in kb_parts if p)
        return squad_block, sources_block, kb_block

    def _snapshot_markdown_artifacts(self, project_id: str, rel_paths: list[str], note: str) -> None:
        pdir = self.repo.project_dir(project_id)
        for rp in rel_paths:
            if rp.endswith(".md"):
                p = pdir / rp
                if p.exists():
                    self.repo.save_snapshot(project_id, rp, p.read_text(encoding="utf-8"), note=note)

    def create_project(
        self,
        name: str,
        idea: str,
        language: str = "pt-BR",
        default_provider: str | None = None,
        alexandria_kbs: list[str] | None = None,
        playbook_id: str | None = None,
    ) -> ProjectState:
        cfg = self.repo.settings.default_provider_config()
        if default_provider:
            cfg.default_provider = default_provider
        else:
            cfg.default_provider = self.providers.first_available(cfg.default_provider)
        if alexandria_kbs is not None:
            cfg.alexandria_kbs = alexandria_kbs
        else:
            local_kbs = [kb.id for kb in self.alexandria.list_knowledge_bases() if kb.source == "local"]
            cfg.alexandria_kbs = local_kbs[:2]

        roster = self.squad_manager.default_roster()
        playbook = None
        if playbook_id:
            playbook, roster = self.playbook_registry.apply_to_roster(playbook_id, roster)

        state = self.repo.create_project(
            name=name,
            idea=idea,
            language=language,
            provider_config=cfg,
            squad=roster,
        )
        if playbook:
            state.decision_log.append(
                DecisionLogEntry(
                    id="DEC-001",
                    title=f"Playbook de Squad aplicado: {playbook.name}",
                    context=playbook.description,
                    decision=f"Squad configurada com Playbook '{playbook.id}'. Dicas: {'; '.join(playbook.discovery_hints)}",
                    rationale="Padronização acelerada por tipo de produto.",
                    stage="discovery",
                    source="manual",
                )
            )
            self.repo.save_state(state)
        return state

    def update_squad(self, project_id: str, roster: SquadRoster) -> ProjectState:
        state = self.repo.load_state(project_id)
        state.squad = roster
        self.repo.save_state(state)
        return state

    async def clarify_stage(
        self,
        project_id: str,
        stage: StageName,
        answers: dict[str, str] | None = None,
        provider_override: str | None = None,
    ) -> ProjectState:
        if stage == StageName.EXPORT:
            raise ValueError("A etapa de exportação não requer clarificação.")

        state = self.repo.load_state(project_id)
        record = state.stages[stage.value]
        if record.status == StageStatus.LOCKED:
            raise ValueError(f"A etapa '{stage.value}' está bloqueada. Aprove a etapa anterior primeiro.")

        # Persist answers from previous round before starting next round
        if answers:
            existing = {q.id: q for q in record.clarifications}
            for qid, ans in answers.items():
                if qid in existing:
                    existing[qid].answer = ans

        provider, fallback, model = self._resolve_providers(project_id, stage.value, provider_override, role="author")
        record.status = StageStatus.RUNNING
        record.last_error = None
        self.repo.save_state(state)
        await self.event_bus.publish(
            project_id,
            "stage_running",
            {"stage": stage.value, "task": "clarify", "provider": provider.provider_id},
        )

        squad_block, sources_block, kb_block = self._context_blocks(project_id, state, stage.value)

        try:
            if stage == StageName.DISCOVERY:
                next_round = record.clarification_round + 1
                sys_p, usr_p = build_discovery_radar_prompts(
                    state=state,
                    round_number=next_round,
                    previous_qa=[q.model_dump() for q in record.clarifications],
                    squad_block=squad_block,
                    sources_block=sources_block,
                    kb_block=kb_block,
                )
                req = LLMRequest(
                    system_prompt=sys_p,
                    user_prompt=usr_p,
                    model=model,
                    metadata={
                        "project_name": state.name,
                        "idea": state.idea,
                        "stage": stage.value,
                        "task": "discovery_radar",
                        "round_number": next_round,
                    },
                )
                radar, resp = await generate_structured(
                    provider=provider,
                    request=req,
                    schema_model=DiscoveryRadarOutput,
                    fallback_provider=fallback,
                )
                record.clarification_round = next_round
                record.discovery_radar = radar.model_dump()
                existing_ids = {q.id for q in record.clarifications}
                for q in radar.questions:
                    qid = q.id if q.id not in existing_ids else f"R{next_round}_{q.id}"
                    record.clarifications.append(
                        ClarificationQA(
                            id=qid,
                            question=q.question,
                            why_it_matters=q.why_it_matters,
                            dimension=q.dimension,
                            round_number=next_round,
                            suggested_options=q.suggested_options,
                        )
                    )
            else:
                sys_p, usr_p = build_clarify_prompts(
                    state=state,
                    stage=stage,
                    squad_block=squad_block,
                    sources_block=sources_block,
                    kb_block=kb_block,
                )
                req = LLMRequest(
                    system_prompt=sys_p,
                    user_prompt=usr_p,
                    model=model,
                    metadata={"project_name": state.name, "idea": state.idea, "stage": stage.value, "task": "clarify"},
                )
                clarification, resp = await generate_structured(
                    provider=provider,
                    request=req,
                    schema_model=ClarificationOutput,
                    fallback_provider=fallback,
                )
                record.clarification_round += 1
                record.clarifications = [
                    ClarificationQA(
                        id=q.id,
                        question=q.question,
                        why_it_matters=q.why_it_matters,
                        dimension=q.dimension,
                        round_number=record.clarification_round,
                        suggested_options=q.suggested_options,
                    )
                    for q in clarification.questions
                ]

            tokens = _estimate_tokens(resp.usage, resp.content)
            state.total_tokens_est += tokens
            record.status = StageStatus.AWAITING_CLARIFICATION
            record.provider_used = resp.provider
            record.model_used = resp.model
            record.updated_at = utc_now_iso()
            self.repo.save_state(state)
            self.repo.log_run(project_id, stage.value, "clarify", resp.provider, resp.model, resp.duration_ms, "ok", tokens_est=tokens)
            await self.event_bus.publish(
                project_id,
                "clarification_needed",
                {"stage": stage.value, "round": record.clarification_round, "questions_count": len(record.clarifications)},
            )
            return state
        except Exception as exc:
            record.status = StageStatus.FAILED
            record.last_error = str(exc)
            self.repo.save_state(state)
            self.repo.log_run(project_id, stage.value, "clarify", provider.provider_id, model or "-", 0, "error", str(exc))
            await self.event_bus.publish(project_id, "stage_failed", {"stage": stage.value, "error": str(exc)})
            raise

    async def _run_cross_review(
        self,
        project_id: str,
        state: ProjectState,
        stage: StageName,
        draft_payload: dict[str, Any],
        provider_override: str | None = None,
    ) -> list[dict[str, Any]]:
        cfg = self.repo.load_project_config(project_id)
        if not cfg.enable_cross_review:
            return []

        squad = self._ensure_squad(state)
        reviewers = self.squad_manager.active_reviewers_for_stage(squad, stage.value)
        if not reviewers:
            return []

        await self.event_bus.publish(
            project_id,
            "cross_review_started",
            {"stage": stage.value, "reviewers": [r.name for r in reviewers]},
        )

        async def _review_one(seat) -> dict[str, Any] | None:
            try:
                prov, fb, mod = self._resolve_providers(
                    project_id,
                    stage.value,
                    seat.provider_override or provider_override,
                    role="reviewer",
                )
                sys_p, usr_p = build_cross_review_prompts(
                    state=state,
                    stage=stage,
                    reviewer_role_id=seat.role_id,
                    reviewer_role_name=seat.name,
                    reviewer_mission=seat.mission,
                    draft_payload=draft_payload,
                )
                req = LLMRequest(
                    system_prompt=sys_p,
                    user_prompt=usr_p,
                    model=mod,
                    metadata={
                        "project_name": state.name,
                        "stage": stage.value,
                        "task": "cross_review",
                        "reviewer_role_id": seat.role_id,
                        "reviewer_role_name": seat.name,
                    },
                )
                fb_obj, resp = await generate_structured(
                    provider=prov,
                    request=req,
                    schema_model=CrossReviewFeedback,
                    fallback_provider=fb,
                    max_repairs=1,
                )
                tokens = _estimate_tokens(resp.usage, resp.content)
                state.total_tokens_est += tokens
                self.repo.log_run(project_id, stage.value, f"review:{seat.role_id}", resp.provider, resp.model, resp.duration_ms, "ok", tokens_est=tokens)
                await self.event_bus.publish(
                    project_id,
                    "cross_review_opinion",
                    {
                        "stage": stage.value,
                        "role_id": seat.role_id,
                        "role_name": seat.name,
                        "verdict": fb_obj.verdict,
                        "score": fb_obj.score,
                    },
                )
                return fb_obj.model_dump()
            except Exception:
                return None

        results = await asyncio.gather(*(_review_one(seat) for seat in reviewers))
        reviews = [r for r in results if r is not None]
        if reviews:
            self.repo.save_checkpoint(project_id, stage.value, "cross_review", {"reviews": reviews}, "squad", "parallel")
            await self.ultron.sync_checkpoint(project_id, stage.value, "cross_review", f"{len(reviews)} pareceres de revisão cruzada")
            await self.event_bus.publish(
                project_id,
                "cross_review_done",
                {"stage": stage.value, "reviews_count": len(reviews)},
            )
        return reviews

    def _run_deterministic_audits(
        self,
        state: ProjectState,
        stage: StageName,
        draft_payload: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], int]:
        squad = self._ensure_squad(state)
        allowed = self.squad_manager.active_skill_ids(squad) or None
        audit_ctx = {
            "stage": stage.value,
            "approved_strategy": state.stages["strategy"].approved_output or state.stages["strategy"].draft_output,
            "approved_discovery": state.stages["discovery"].approved_output or state.stages["discovery"].draft_output,
        }
        checks = self.skill_registry.run_deterministic_for_stage(
            stage=stage.value,
            payload=draft_payload,
            context=audit_ctx,
            allowed_skill_ids=allowed,
        )
        # Ensure core stage linters always run (zero token cost!)
        mandatory_by_stage = {
            StageName.BUSINESS: ["finops-calculator"],
            StageName.ARCHITECT: ["openapi-linter", "sql-ddl-linter", "diagram-linter"],
            StageName.SECURITY_QA: ["security-qa-audit"],
        }
        seen_ids = {c.skill_id for c in checks}
        for req_id in [*mandatory_by_stage.get(stage, []), "stage-consistency-audit"]:
            if req_id not in seen_ids and self.skill_registry.get(req_id):
                checks.append(self.skill_registry.run_deterministic_skill(req_id, draft_payload, audit_ctx))
                seen_ids.add(req_id)

        dicts = [c.model_dump() for c in checks]
        if not checks:
            return dicts, 95
        avg = int(round(sum(c.score for c in checks) / len(checks)))
        return dicts, avg

    async def run_stage(
        self,
        project_id: str,
        stage: StageName,
        answers: dict[str, str] | None = None,
        provider_override: str | None = None,
        resume_from_checkpoint: bool = False,
    ) -> ProjectState:
        if stage == StageName.EXPORT:
            return await self.export_all(project_id)

        state = self.repo.load_state(project_id)
        record = state.stages[stage.value]
        if record.status == StageStatus.LOCKED:
            raise ValueError(f"A etapa '{stage.value}' está bloqueada. Aprove a etapa anterior primeiro.")

        if answers:
            existing_by_id = {q.id: q for q in record.clarifications}
            for qid, ans in answers.items():
                if qid in existing_by_id:
                    existing_by_id[qid].answer = ans
                else:
                    record.clarifications.append(ClarificationQA(id=qid, question=qid, answer=ans))

        provider, fallback, model = self._resolve_providers(project_id, stage.value, provider_override, role="author")
        record.status = StageStatus.RUNNING
        record.last_error = None
        self.repo.save_state(state)
        await self.event_bus.publish(
            project_id,
            "stage_running",
            {"stage": stage.value, "task": "generate", "provider": provider.provider_id},
        )

        squad_block, sources_block, kb_block = self._context_blocks(project_id, state, stage.value)

        try:
            reused_checkpoint = (
                self.repo.get_latest_checkpoint(project_id, stage.value, "author_draft")
                if resume_from_checkpoint
                else None
            )
            if reused_checkpoint:
                draft_dict = reused_checkpoint["payload"]
                used_provider = reused_checkpoint["provider"]
                used_model = reused_checkpoint["model"]
            else:
                sys_p, usr_p = build_stage_prompts(
                    state=state,
                    stage=stage,
                    clarifications=[q.model_dump() for q in record.clarifications],
                    feedback=None,
                    squad_block=squad_block,
                    sources_block=sources_block,
                    kb_block=kb_block,
                )
                req = LLMRequest(
                    system_prompt=sys_p,
                    user_prompt=usr_p,
                    model=model,
                    metadata={"project_name": state.name, "idea": state.idea, "stage": stage.value, "task": "stage"},
                )
                schema_cls = STAGE_SCHEMA_MAP[stage]
                validated, resp = await generate_structured(
                    provider=provider,
                    request=req,
                    schema_model=schema_cls,
                    fallback_provider=fallback,
                )
                draft_dict = validated.model_dump()
                used_provider = resp.provider
                used_model = resp.model
                tokens = _estimate_tokens(resp.usage, resp.content)
                state.total_tokens_est += tokens
                self.repo.log_run(project_id, stage.value, "generate", used_provider, used_model, resp.duration_ms, "ok", tokens_est=tokens)
                self.repo.save_checkpoint(project_id, stage.value, "author_draft", draft_dict, used_provider, used_model)
                await self.ultron.sync_checkpoint(project_id, stage.value, "author_draft", f"Rascunho v{record.version + 1} gerado")
                await self.event_bus.publish(project_id, "author_done", {"stage": stage.value, "provider": used_provider})

            # Parallel Cross-Review in War Room
            reviews = await self._run_cross_review(project_id, state, stage, draft_dict, provider_override=provider_override)
            # Zero-token Deterministic Skills Audit
            det_checks, det_score = self._run_deterministic_audits(state, stage, draft_dict)
            await self.event_bus.publish(
                project_id,
                "deterministic_checks_done",
                {
                    "stage": stage.value,
                    "checks_count": len(det_checks),
                    "passed_count": sum(1 for c in det_checks if c.get("passed")),
                    "score": det_score,
                },
            )
            review_avg = int(round(sum(r.get("score", 85) for r in reviews) / len(reviews))) if reviews else det_score
            quality_score = int(round((det_score * 0.6) + (review_avg * 0.4)))

            record.draft_output = draft_dict
            record.cross_reviews = reviews
            record.deterministic_checks = det_checks
            record.quality_score = quality_score
            record.version += 1
            record.provider_used = used_provider
            record.model_used = used_model
            record.status = StageStatus.AWAITING_APPROVAL
            record.updated_at = utc_now_iso()

            generated_files = export_stage_artifacts(
                project_dir=self.repo.project_dir(project_id),
                state=state,
                stage=stage,
                payload=record.draft_output,
            )
            record.artifacts = generated_files
            self._snapshot_markdown_artifacts(project_id, generated_files, note=f"Geração {stage.value} v{record.version}")
            self.repo.save_state(state)
            await self.event_bus.publish(
                project_id,
                "gate_ready",
                {"stage": stage.value, "version": record.version, "quality_score": quality_score, "artifacts": generated_files},
            )
            return state
        except Exception as exc:
            record.status = StageStatus.FAILED
            record.last_error = str(exc)
            self.repo.save_state(state)
            self.repo.log_run(project_id, stage.value, "generate", provider.provider_id, model or "-", 0, "error", str(exc))
            await self.event_bus.publish(project_id, "stage_failed", {"stage": stage.value, "error": str(exc)})
            raise

    async def refine_stage(
        self,
        project_id: str,
        stage: StageName,
        feedback: str,
        provider_override: str | None = None,
    ) -> ProjectState:
        if stage == StageName.EXPORT:
            raise ValueError("A etapa de exportação não suporta refinamento textual.")

        state = self.repo.load_state(project_id)
        record = state.stages[stage.value]
        if not record.draft_output and not record.approved_output:
            raise ValueError(f"Execute a etapa '{stage.value}' antes de solicitar refinamento.")
        if not record.draft_output and record.approved_output:
            record.draft_output = record.approved_output

        provider, fallback, model = self._resolve_providers(project_id, stage.value, provider_override, role="author")
        record.status = StageStatus.RUNNING
        record.last_feedback = feedback
        record.last_error = None
        self.repo.save_state(state)
        await self.event_bus.publish(project_id, "stage_running", {"stage": stage.value, "task": "refine"})

        squad_block, sources_block, kb_block = self._context_blocks(project_id, state, stage.value)
        sys_p, usr_p = build_stage_prompts(
            state=state,
            stage=stage,
            clarifications=[q.model_dump() for q in record.clarifications],
            feedback=feedback,
            squad_block=squad_block,
            sources_block=sources_block,
            kb_block=kb_block,
        )
        req = LLMRequest(
            system_prompt=sys_p,
            user_prompt=usr_p,
            model=model,
            metadata={"project_name": state.name, "idea": state.idea, "stage": stage.value, "task": "stage", "feedback": feedback},
        )
        schema_cls = STAGE_SCHEMA_MAP[stage]

        try:
            validated, resp = await generate_structured(
                provider=provider,
                request=req,
                schema_model=schema_cls,
                fallback_provider=fallback,
            )
            draft_dict = validated.model_dump()
            tokens = _estimate_tokens(resp.usage, resp.content)
            state.total_tokens_est += tokens
            self.repo.save_checkpoint(project_id, stage.value, "author_draft", draft_dict, resp.provider, resp.model)

            det_checks, det_score = self._run_deterministic_audits(state, stage, draft_dict)
            record.draft_output = draft_dict
            record.deterministic_checks = det_checks
            record.quality_score = det_score
            record.version += 1
            record.provider_used = resp.provider
            record.model_used = resp.model
            record.status = StageStatus.AWAITING_APPROVAL
            record.updated_at = utc_now_iso()

            generated_files = export_stage_artifacts(
                project_dir=self.repo.project_dir(project_id),
                state=state,
                stage=stage,
                payload=record.draft_output,
            )
            record.artifacts = generated_files
            self._snapshot_markdown_artifacts(project_id, generated_files, note=f"Refinamento v{record.version}: {feedback[:60]}")
            self.repo.save_state(state)
            self.repo.log_run(project_id, stage.value, "refine", resp.provider, resp.model, resp.duration_ms, "ok", tokens_est=tokens)
            await self.event_bus.publish(project_id, "gate_ready", {"stage": stage.value, "version": record.version, "artifacts": generated_files})
            return state
        except Exception as exc:
            record.status = StageStatus.FAILED
            record.last_error = str(exc)
            self.repo.save_state(state)
            self.repo.log_run(project_id, stage.value, "refine", provider.provider_id, model or "-", 0, "error", str(exc))
            raise

    async def refine_artifact_section(
        self,
        project_id: str,
        relative_path: str,
        selected_text: str,
        instruction: str,
        provider_override: str | None = None,
    ) -> dict[str, Any]:
        state = self.repo.load_state(project_id)
        target = self.repo.resolve_artifact_path(project_id, relative_path)
        if not target.exists():
            raise FileNotFoundError(f"Artefato '{relative_path}' não encontrado.")
        original_content = target.read_text(encoding="utf-8")
        if selected_text not in original_content:
            raise ValueError("O trecho selecionado não foi encontrado no artefato.")

        provider, fallback, model = self._resolve_providers(project_id, "general", provider_override, role="author")
        sys_p, usr_p = build_section_refine_prompts(state, relative_path, selected_text, instruction)
        req = LLMRequest(
            system_prompt=sys_p,
            user_prompt=usr_p,
            model=model,
            metadata={
                "project_name": state.name,
                "task": "refine_section",
                "selected_text": selected_text,
                "instruction": instruction,
            },
        )
        refined, resp = await generate_structured(provider, req, SectionRefineOutput, fallback_provider=fallback)
        updated_content = original_content.replace(selected_text, refined.replacement_markdown, 1)
        saved = self.repo.update_artifact_text(
            project_id,
            relative_path,
            updated_content,
            note=f"Chat no trecho: {instruction[:60]}",
        )
        tokens = _estimate_tokens(resp.usage, resp.content)
        state.total_tokens_est += tokens
        self.repo.save_state(state)
        self.repo.log_run(project_id, "section", "refine_section", resp.provider, resp.model, resp.duration_ms, "ok", tokens_est=tokens)
        return {**saved, "change_summary": refined.change_summary, "content": updated_content}

    async def skip_stage(self, project_id: str, stage: StageName, reason: str | None = None) -> ProjectState:
        """Skip an optional modular stage (business, ux, security_qa) and unlock the next one."""
        if stage not in OPTIONAL_STAGES:
            raise ValueError(f"A etapa '{stage.value}' é obrigatória e não pode ser pulada.")
        state = self.repo.load_state(project_id)
        record = state.stages[stage.value]
        if record.status == StageStatus.LOCKED:
            raise ValueError(f"A etapa '{stage.value}' ainda está bloqueada.")

        record.status = StageStatus.SKIPPED
        record.updated_at = utc_now_iso()
        entry = DecisionLogEntry(
            id=f"DEC-{len(state.decision_log) + 1:03d}",
            title=f"Etapa opcional pulada: {stage.value.title()}",
            context="Personalização modular do fluxo deste projeto.",
            decision=reason.strip() if reason else f"Etapa '{stage.value}' marcada como pulada para manter escopo enxuto.",
            rationale="Controle modular por blocos ligáveis.",
            stage=stage.value,
            source="gate",
        )
        state.decision_log.append(entry)
        await self.ultron.sync_decision(project_id, entry.model_dump())

        idx = STAGE_ORDER.index(stage)
        if idx + 1 < len(STAGE_ORDER):
            next_stage = STAGE_ORDER[idx + 1]
            next_rec = state.stages[next_stage.value]
            if next_rec.status == StageStatus.LOCKED:
                next_rec.status = StageStatus.PENDING
            state.current_stage = next_stage

        self.repo.save_state(state)
        await self.event_bus.publish(project_id, "stage_skipped", {"stage": stage.value, "current_stage": state.current_stage.value})
        return state

    async def approve_stage(self, project_id: str, stage: StageName, note: str | None = None) -> ProjectState:
        state = self.repo.load_state(project_id)
        record = state.stages[stage.value]
        if stage != StageName.EXPORT and not record.draft_output:
            raise ValueError(f"Não há rascunho gerado para aprovar na etapa '{stage.value}'.")

        if stage != StageName.EXPORT:
            record.approved_output = record.draft_output
        record.status = StageStatus.APPROVED
        record.updated_at = utc_now_iso()

        entry = DecisionLogEntry(
            id=f"DEC-{len(state.decision_log) + 1:03d}",
            title=f"Aprovação do Gate: {stage.value.title()} (v{record.version})",
            context=f"Revisão humana dos artefatos da etapa '{stage.value}'.",
            decision=note.strip() if note else f"Artefatos da etapa '{stage.value}' aprovados como linha de base.",
            rationale="Validação explícita no Decision Gate antes de propagar contexto.",
            stage=stage.value,
            source="gate",
        )
        state.decision_log.append(entry)
        await self.ultron.sync_decision(project_id, entry.model_dump())

        idx = STAGE_ORDER.index(stage)
        if idx + 1 < len(STAGE_ORDER):
            next_stage = STAGE_ORDER[idx + 1]
            next_rec = state.stages[next_stage.value]
            if next_rec.status == StageStatus.LOCKED:
                next_rec.status = StageStatus.PENDING
            state.current_stage = next_stage

        self.repo.save_state(state)
        build_traceability_graph(state, project_dir=self.repo.project_dir(project_id))
        await self.event_bus.publish(project_id, "stage_approved", {"stage": stage.value, "current_stage": state.current_stage.value})
        return state

    async def summon_war_room(
        self,
        project_id: str,
        question: str,
        role_ids: list[str] | None = None,
        provider_override: str | None = None,
    ) -> WarRoomResponse:
        state = self.repo.load_state(project_id)
        squad = self._ensure_squad(state)
        seat_map = squad.seat_map()
        chosen = role_ids or [s.role_id for s in squad.active_ai_seats()[:3]] or ["pm", "architect", "appsec"]
        descriptions = [
            f"- {seat_map[r].name} ({r}): {seat_map[r].mission}" if r in seat_map else f"- {r}"
            for r in chosen
        ]
        _, sources_block, kb_block = self._context_blocks(project_id, state, state.current_stage.value)
        provider, fallback, model = self._resolve_providers(project_id, "advisor", provider_override, role="advisor")
        sys_p, usr_p = build_war_room_prompts(state, question, descriptions, sources_block=sources_block, kb_block=kb_block)
        req = LLMRequest(
            system_prompt=sys_p,
            user_prompt=usr_p,
            model=model,
            metadata={
                "project_name": state.name,
                "task": "war_room",
                "question": question,
                "roles_summoned": chosen,
            },
        )
        wr, resp = await generate_structured(provider, req, WarRoomResponse, fallback_provider=fallback)
        tokens = _estimate_tokens(resp.usage, resp.content)
        state.total_tokens_est += tokens
        state.war_room_history.append(
            {
                "timestamp": utc_now_iso(),
                "provider": resp.provider,
                "model": resp.model,
                "response": wr.model_dump(),
            }
        )
        self.repo.save_state(state)
        self.repo.log_run(project_id, "war_room", "summon", resp.provider, resp.model, resp.duration_ms, "ok", tokens_est=tokens)
        await self.event_bus.publish(project_id, "war_room_replied", {"roles": chosen, "question": question})
        return wr

    async def ask_advisor(
        self,
        project_id: str,
        question: str,
        stage: str | None = None,
        provider_override: str | None = None,
    ) -> AdvisorOutput:
        state = self.repo.load_state(project_id)
        _, sources_block, kb_block = self._context_blocks(project_id, state, stage or state.current_stage.value)
        provider, fallback, model = self._resolve_providers(project_id, "advisor", provider_override, role="advisor")
        sys_p, usr_p = build_advisor_prompts(state, question, stage, sources_block=sources_block, kb_block=kb_block)
        req = LLMRequest(
            system_prompt=sys_p,
            user_prompt=usr_p,
            model=model,
            metadata={
                "project_name": state.name,
                "idea": state.idea,
                "stage": stage or state.current_stage.value,
                "task": "advisor",
                "question": question,
            },
        )
        advice, resp = await generate_structured(provider, req, AdvisorOutput, fallback_provider=fallback)
        tokens = _estimate_tokens(resp.usage, resp.content)
        state.total_tokens_est += tokens
        state.advisor_history.append(
            {
                "timestamp": utc_now_iso(),
                "stage": stage or state.current_stage.value,
                "provider": resp.provider,
                "model": resp.model,
                "advice": advice.model_dump(),
            }
        )
        self.repo.save_state(state)
        self.repo.log_run(project_id, "advisor", "advise", resp.provider, resp.model, resp.duration_ms, "ok", tokens_est=tokens)
        await self.event_bus.publish(project_id, "advisor_replied", {"question": question})
        return advice

    async def record_decision(
        self,
        project_id: str,
        title: str,
        context: str,
        decision: str,
        rationale: str,
        stage: str = "general",
        source: str = "advisor",
    ) -> DecisionLogEntry:
        state = self.repo.load_state(project_id)
        entry = DecisionLogEntry(
            id=f"DEC-{len(state.decision_log) + 1:03d}",
            title=title,
            context=context,
            decision=decision,
            rationale=rationale,
            stage=stage,
            source=source,
        )
        state.decision_log.append(entry)
        self.repo.save_state(state)
        await self.ultron.sync_decision(project_id, entry.model_dump())
        await self.event_bus.publish(project_id, "decision_recorded", {"decision_id": entry.id, "title": entry.title})
        return entry

    async def export_all(self, project_id: str) -> ProjectState:
        state = self.repo.load_state(project_id)
        export_rec = state.stages[StageName.EXPORT.value]
        export_rec.status = StageStatus.RUNNING
        self.repo.save_state(state)

        files = export_project_bundle(self.repo.project_dir(project_id), state)
        export_rec.artifacts = files
        export_rec.version += 1
        export_rec.status = StageStatus.APPROVED
        export_rec.updated_at = utc_now_iso()
        state.current_stage = StageName.EXPORT
        self.repo.save_state(state)
        await self.event_bus.publish(project_id, "export_completed", {"artifacts": files})
        return state

    async def publish_to_minerva(
        self,
        project_id: str,
        relative_paths: list[str] | None = None,
    ) -> MinervaPublishResult:
        state = self.repo.load_state(project_id)
        return await self.minerva.publish_project_artifacts(
            project_dir=self.repo.project_dir(project_id),
            project_id=state.id,
            project_name=state.name,
            relative_paths=relative_paths,
        )

    def get_traceability(self, project_id: str) -> TraceabilityGraph:
        state = self.repo.load_state(project_id)
        return build_traceability_graph(state, project_dir=self.repo.project_dir(project_id))

    def analyze_impact(
        self,
        project_id: str,
        node_id: str | None = None,
        change_description: str = "",
    ) -> ImpactAnalysisResult:
        graph = self.get_traceability(project_id)
        return compute_deterministic_impact(graph, node_id=node_id, change_description=change_description)

    def save_baseline(self, project_id: str, label: str, note: str = "") -> BaselineSummary:
        state = self.repo.load_state(project_id)
        return create_baseline(self.repo.project_dir(project_id), state, label=label, note=note)

    def get_baselines(self, project_id: str) -> list[BaselineSummary]:
        if not self.repo.exists(project_id):
            raise FileNotFoundError(f"Projeto '{project_id}' não encontrado.")
        return list_baselines(self.repo.project_dir(project_id))

    def compare_project_baselines(self, project_id: str, from_label: str, to_label: str) -> BaselineComparison:
        if not self.repo.exists(project_id):
            raise FileNotFoundError(f"Projeto '{project_id}' não encontrado.")
        return compare_baselines(self.repo.project_dir(project_id), from_label, to_label)

    def build_handoff(self, project_id: str, target_repo_path: str | None = None) -> HandoffManifest:
        state = self.repo.load_state(project_id)
        from pathlib import Path

        target = Path(target_repo_path) if target_repo_path else None
        return generate_dev_handoff(self.repo.project_dir(project_id), state, target_repo_dir=target)

    def get_handoff(self, project_id: str) -> HandoffManifest | None:
        if not self.repo.exists(project_id):
            raise FileNotFoundError(f"Projeto '{project_id}' não encontrado.")
        return load_handoff_manifest(self.repo.project_dir(project_id))

    async def run_coding_task(
        self,
        project_id: str,
        task_id: str,
        provider_id: str = "cli:claude",
        target_repo_path: str | None = None,
        test_command: str | None = None,
        dry_run: bool = True,
    ) -> CodingTaskExecutionResult:
        if not self.repo.exists(project_id):
            raise FileNotFoundError(f"Projeto '{project_id}' não encontrado.")
        res = await execute_coding_task(
            project_dir=self.repo.project_dir(project_id),
            task_id=task_id,
            providers=self.providers,
            provider_id=provider_id,
            target_repo_path=target_repo_path,
            test_command=test_command,
            dry_run=dry_run,
        )
        await self.event_bus.publish(project_id, "coding_task_completed", {"task_id": task_id, "status": res.status})
        return res
