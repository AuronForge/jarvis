"""MCP JSON-RPC 2.0 server exposing Jarvis Hybrid Team tools and resources."""

from __future__ import annotations

import json
from typing import Any

from ..collaboration import CollaborationStore
from ..integrations.alexandria_bridge import AlexandriaBridge
from ..integrations.minerva_bridge import MinervaBridge
from ..integrations.ultron_bridge import UltronBridge
from ..memory.lessons import LessonsMemory
from ..models.project import StageName
from ..orchestrator.pipeline import PipelineOrchestrator
from ..providers.registry import ProviderRegistry
from ..squad.models import SeatMode, SquadRoster
from ..squad.playbooks import PlaybookRegistry
from ..squad.roster import SquadManager
from ..squad.skill_runtime import SkillRegistry
from ..storage.repository import ProjectRepository

MCP_PROTOCOL_VERSION = "2024-11-05"


def _tool(name: str, description: str, properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required or [],
        },
    }


class JarvisMCPServer:
    """Handles MCP JSON-RPC 2.0 requests (initialize, tools/list, tools/call, resources/list, resources/read)."""

    def __init__(
        self,
        orchestrator: PipelineOrchestrator,
        repo: ProjectRepository,
        providers: ProviderRegistry,
        squad_manager: SquadManager,
        skill_registry: SkillRegistry,
        playbook_registry: PlaybookRegistry,
        lessons_memory: LessonsMemory,
        collab_store: CollaborationStore,
        ultron: UltronBridge,
        alexandria: AlexandriaBridge,
        minerva: MinervaBridge,
    ) -> None:
        self.orchestrator = orchestrator
        self.repo = repo
        self.providers = providers
        self.squad_manager = squad_manager
        self.skill_registry = skill_registry
        self.playbook_registry = playbook_registry
        self.lessons_memory = lessons_memory
        self.collab_store = collab_store
        self.ultron = ultron
        self.alexandria = alexandria
        self.minerva = minerva

    def tool_definitions(self) -> list[dict[str, Any]]:
        stage_enum = [s.value for s in StageName]
        return [
            _tool(
                "jarvis_doctor",
                "Diagnostica provedores de IA (CLIs locais + APIs), 16 papéis, skills, playbooks e bridges Ultron/Alexandria/Minerva.",
                {},
            ),
            _tool(
                "jarvis_list_projects",
                "Lista todos os projetos de produto no workspace do Jarvis com estágio atual e contagem de decisões.",
                {},
            ),
            _tool(
                "jarvis_create_project",
                "Cria um novo projeto Jarvis aplicando opcionalmente um Playbook de Squad (saas-b2b, app-mobile, api-microservice, produto-ia-rag, ecommerce).",
                {
                    "name": {"type": "string", "description": "Nome do produto/projeto"},
                    "idea": {"type": "string", "description": "Descrição inicial da ideia do produto"},
                    "playbook_id": {"type": "string", "description": "ID opcional do Playbook de Squad"},
                    "default_provider": {"type": "string", "description": "Provedor padrão opcional (ex: cli:claude, api:gemini, mock:demo)"},
                },
                required=["name", "idea"],
            ),
            _tool(
                "jarvis_get_project",
                "Retorna o estado completo do projeto, Squad Híbrida, etapas, artefatos, anexos do Context Hub e Decision Log.",
                {"project_id": {"type": "string"}},
                required=["project_id"],
            ),
            _tool(
                "jarvis_update_squad",
                "Atualiza o modo de cadeiras da Squad Híbrida (ex: {'pm': 'agent', 'architect': 'human', 'mobile': 'off'}).",
                {
                    "project_id": {"type": "string"},
                    "seat_modes": {
                        "type": "object",
                        "description": "Mapa role_id -> 'agent' | 'hybrid' | 'human' | 'off'",
                    },
                },
                required=["project_id", "seat_modes"],
            ),
            _tool(
                "jarvis_clarify_stage",
                "Executa uma rodada do Discovery Radar (7 dimensões) ou gera perguntas de clarificação para a etapa.",
                {
                    "project_id": {"type": "string"},
                    "stage": {"type": "string", "enum": stage_enum},
                    "answers": {"type": "object", "description": "Respostas da rodada anterior (opcional)"},
                    "provider": {"type": "string"},
                },
                required=["project_id", "stage"],
            ),
            _tool(
                "jarvis_run_stage",
                "Executa uma etapa da Squad Híbrida (com Revisão Cruzada paralela, Skills Determinísticas 0-token e geração de artefatos).",
                {
                    "project_id": {"type": "string"},
                    "stage": {"type": "string", "enum": stage_enum},
                    "answers": {"type": "object"},
                    "provider": {"type": "string"},
                    "resume_from_checkpoint": {"type": "boolean"},
                },
                required=["project_id", "stage"],
            ),
            _tool(
                "jarvis_refine_stage",
                "Solicita refinamento direcionado de uma etapa com feedback antes de aprovar o Decision Gate.",
                {
                    "project_id": {"type": "string"},
                    "stage": {"type": "string", "enum": stage_enum},
                    "feedback": {"type": "string"},
                    "provider": {"type": "string"},
                },
                required=["project_id", "stage", "feedback"],
            ),
            _tool(
                "jarvis_approve_stage",
                "Aprova o Decision Gate de uma etapa, grava no Decision Log + Ultron e libera a próxima fase.",
                {
                    "project_id": {"type": "string"},
                    "stage": {"type": "string", "enum": stage_enum},
                    "note": {"type": "string"},
                },
                required=["project_id", "stage"],
            ),
            _tool(
                "jarvis_skip_stage",
                "Pula uma etapa modular opcional (business, ux, security_qa) e libera a próxima etapa.",
                {
                    "project_id": {"type": "string"},
                    "stage": {"type": "string", "enum": ["business", "ux", "security_qa"]},
                    "reason": {"type": "string"},
                },
                required=["project_id", "stage"],
            ),
            _tool(
                "jarvis_summon_war_room",
                "Convoca especialistas da Squad na Sala de Guerra (ex: ['pm', 'architect', 'appsec']) para debater e destravar uma decisão.",
                {
                    "project_id": {"type": "string"},
                    "question": {"type": "string"},
                    "role_ids": {"type": "array", "items": {"type": "string"}},
                    "provider": {"type": "string"},
                },
                required=["project_id", "question"],
            ),
            _tool(
                "jarvis_ask_advisor",
                "Consulta o Decision Advisor comparando opções com prós, contras e recomendação.",
                {
                    "project_id": {"type": "string"},
                    "question": {"type": "string"},
                    "stage": {"type": "string"},
                    "provider": {"type": "string"},
                },
                required=["project_id", "question"],
            ),
            _tool(
                "jarvis_record_decision",
                "Registra formalmente uma decisão no Decision Log do projeto (e sincroniza com Ultron se conectado).",
                {
                    "project_id": {"type": "string"},
                    "title": {"type": "string"},
                    "decision": {"type": "string"},
                    "context": {"type": "string"},
                    "rationale": {"type": "string"},
                    "stage": {"type": "string"},
                },
                required=["project_id", "title", "decision"],
            ),
            _tool(
                "jarvis_get_traceability",
                "Constrói e retorna o Grafo de Rastreabilidade determinístico (0 tokens) com cobertura QA e nós órfãos.",
                {"project_id": {"type": "string"}},
                required=["project_id"],
            ),
            _tool(
                "jarvis_analyze_impact",
                "Executa Análise de Impacto determinística (BFS) para um nó do grafo ou descrição de mudança.",
                {
                    "project_id": {"type": "string"},
                    "node_id": {"type": "string"},
                    "change_description": {"type": "string"},
                },
                required=["project_id"],
            ),
            _tool(
                "jarvis_generate_handoff",
                "Gera o Pacote Dev-Ready (CLAUDE.md, AGENTS.md, specs/, openapi.yaml, schema.sql e tasks/ ordenadas topologicamente).",
                {
                    "project_id": {"type": "string"},
                    "target_repo_path": {"type": "string", "description": "Caminho opcional de repositório destino"},
                },
                required=["project_id"],
            ),
            _tool(
                "jarvis_read_artifact",
                "Lê o conteúdo textual de um artefato do projeto (.md, .yaml, .sql, .mmd, .sd, .html, .json).",
                {
                    "project_id": {"type": "string"},
                    "relative_path": {"type": "string"},
                },
                required=["project_id", "relative_path"],
            ),
            _tool(
                "jarvis_publish_minerva",
                "Publica os artefatos Markdown e protótipos HTML do projeto na Minerva como Rascunho (/p/{slug}).",
                {
                    "project_id": {"type": "string"},
                    "paths": {"type": "array", "items": {"type": "string"}},
                },
                required=["project_id"],
            ),
        ]

    def resource_definitions(self) -> list[dict[str, Any]]:
        return [
            {
                "uri": "jarvis://roles",
                "name": "Jarvis 16 Squad Roles",
                "description": "Catálogo oficial dos 16 papéis especialistas da Squad Híbrida",
                "mimeType": "application/json",
            },
            {
                "uri": "jarvis://skills",
                "name": "Jarvis Hybrid Skills Catalog",
                "description": "Skills determinísticas (0 tokens) e de IA carregadas do diretório skills/",
                "mimeType": "application/json",
            },
            {
                "uri": "jarvis://playbooks",
                "name": "Jarvis Squad Playbooks",
                "description": "Playbooks prontos por tipo de produto (SaaS B2B, Mobile, API, IA/RAG, E-commerce)",
                "mimeType": "application/json",
            },
            {
                "uri": "jarvis://lessons",
                "name": "Jarvis Cross-Project Lessons Learned",
                "description": "Memória institucional de lições aprendidas aplicadas a novos projetos",
                "mimeType": "application/json",
            },
        ]

    async def _dispatch_tool(self, name: str, args: dict[str, Any]) -> Any:
        if name == "jarvis_doctor":
            return {
                "roles_count": len(self.squad_manager.list_roles()),
                "skills_count": len(self.skill_registry.list_skills()),
                "playbooks_count": len(self.playbook_registry.list_playbooks()),
                "lessons_count": len(self.lessons_memory.list_lessons()),
                "providers": [p.model_dump() for p in self.providers.list_statuses()],
                "bridges": [
                    self.ultron.status().model_dump(),
                    self.alexandria.status().model_dump(),
                    self.minerva.status().model_dump(),
                ],
            }
        if name == "jarvis_list_projects":
            return [p.model_dump() for p in self.repo.list_projects()]
        if name == "jarvis_create_project":
            return self.orchestrator.create_project(
                name=str(args["name"]),
                idea=str(args["idea"]),
                default_provider=args.get("default_provider"),
                playbook_id=args.get("playbook_id"),
            ).model_dump()
        if name == "jarvis_get_project":
            pid = str(args["project_id"])
            state = self.repo.load_state(pid)
            return {
                "state": state.model_dump(),
                "artifacts": [a.model_dump() for a in self.repo.list_artifacts(pid)],
            }
        if name == "jarvis_update_squad":
            pid = str(args["project_id"])
            state = self.repo.load_state(pid)
            if not state.squad.seats:
                state.squad = self.squad_manager.default_roster()
            modes = args.get("seat_modes") or {}
            updated_seats = []
            for seat in state.squad.seats:
                m = modes.get(seat.role_id)
                if m in ("agent", "hybrid", "human", "off"):
                    updated_seats.append(seat.model_copy(update={"mode": SeatMode(m)}))
                else:
                    updated_seats.append(seat)
            saved = self.orchestrator.update_squad(pid, SquadRoster(seats=updated_seats))
            return saved.squad.model_dump()
        if name == "jarvis_clarify_stage":
            return (
                await self.orchestrator.clarify_stage(
                    project_id=str(args["project_id"]),
                    stage=StageName(args["stage"]),
                    answers=args.get("answers"),
                    provider_override=args.get("provider"),
                )
            ).model_dump()
        if name == "jarvis_run_stage":
            return (
                await self.orchestrator.run_stage(
                    project_id=str(args["project_id"]),
                    stage=StageName(args["stage"]),
                    answers=args.get("answers"),
                    provider_override=args.get("provider"),
                    resume_from_checkpoint=bool(args.get("resume_from_checkpoint", False)),
                )
            ).model_dump()
        if name == "jarvis_refine_stage":
            return (
                await self.orchestrator.refine_stage(
                    project_id=str(args["project_id"]),
                    stage=StageName(args["stage"]),
                    feedback=str(args["feedback"]),
                    provider_override=args.get("provider"),
                )
            ).model_dump()
        if name == "jarvis_approve_stage":
            return (
                await self.orchestrator.approve_stage(
                    project_id=str(args["project_id"]),
                    stage=StageName(args["stage"]),
                    note=args.get("note"),
                )
            ).model_dump()
        if name == "jarvis_skip_stage":
            return (
                await self.orchestrator.skip_stage(
                    project_id=str(args["project_id"]),
                    stage=StageName(args["stage"]),
                    reason=args.get("reason"),
                )
            ).model_dump()
        if name == "jarvis_summon_war_room":
            return (
                await self.orchestrator.summon_war_room(
                    project_id=str(args["project_id"]),
                    question=str(args["question"]),
                    role_ids=args.get("role_ids"),
                    provider_override=args.get("provider"),
                )
            ).model_dump()
        if name == "jarvis_ask_advisor":
            return (
                await self.orchestrator.ask_advisor(
                    project_id=str(args["project_id"]),
                    question=str(args["question"]),
                    stage=args.get("stage"),
                    provider_override=args.get("provider"),
                )
            ).model_dump()
        if name == "jarvis_record_decision":
            return (
                await self.orchestrator.record_decision(
                    project_id=str(args["project_id"]),
                    title=str(args["title"]),
                    context=str(args.get("context", "")),
                    decision=str(args["decision"]),
                    rationale=str(args.get("rationale", "")),
                    stage=str(args.get("stage", "general")),
                    source="mcp",
                )
            ).model_dump()
        if name == "jarvis_get_traceability":
            return self.orchestrator.get_traceability(str(args["project_id"])).model_dump()
        if name == "jarvis_analyze_impact":
            return self.orchestrator.analyze_impact(
                str(args["project_id"]),
                node_id=args.get("node_id"),
                change_description=str(args.get("change_description", "")),
            ).model_dump()
        if name == "jarvis_generate_handoff":
            return self.orchestrator.build_handoff(
                str(args["project_id"]),
                target_repo_path=args.get("target_repo_path"),
            ).model_dump()
        if name == "jarvis_read_artifact":
            pid = str(args["project_id"])
            rp = str(args["relative_path"])
            target = self.repo.resolve_artifact_path(pid, rp)
            if not target.exists():
                raise FileNotFoundError(f"Artefato '{rp}' não encontrado.")
            return {"relative_path": rp, "content": target.read_text(encoding="utf-8", errors="replace")}
        if name == "jarvis_publish_minerva":
            return (
                await self.orchestrator.publish_to_minerva(
                    str(args["project_id"]),
                    relative_paths=args.get("paths"),
                )
            ).model_dump()
        raise ValueError(f"Ferramenta MCP desconhecida: '{name}'")

    def _read_resource(self, uri: str) -> str:
        if uri == "jarvis://roles":
            return json.dumps([r.model_dump() for r in self.squad_manager.list_roles()], ensure_ascii=False, indent=2)
        if uri == "jarvis://skills":
            return json.dumps([s.model_dump() for s in self.skill_registry.list_skills()], ensure_ascii=False, indent=2)
        if uri == "jarvis://playbooks":
            return json.dumps([p.model_dump() for p in self.playbook_registry.list_playbooks()], ensure_ascii=False, indent=2)
        if uri == "jarvis://lessons":
            return json.dumps([l.model_dump() for l in self.lessons_memory.list_lessons()], ensure_ascii=False, indent=2)
        raise FileNotFoundError(f"Recurso MCP desconhecido: '{uri}'")

    async def handle_jsonrpc(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        """Process a single MCP JSON-RPC 2.0 request and return the response envelope."""
        req_id = payload.get("id")
        method = str(payload.get("method") or "")
        params = payload.get("params") or {}

        # Notifications have no `id` and expect no JSON-RPC result
        if method == "notifications/initialized":
            return None

        try:
            if method == "initialize":
                result: Any = {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {"tools": {}, "resources": {}},
                    "serverInfo": {"name": "jarvis", "version": "1.0.0"},
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": self.tool_definitions()}
            elif method == "tools/call":
                tool_name = str(params.get("name") or "")
                arguments = params.get("arguments") or {}
                out = await self._dispatch_tool(tool_name, arguments)
                result = {
                    "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}],
                    "isError": False,
                }
            elif method == "resources/list":
                result = {"resources": self.resource_definitions()}
            elif method == "resources/read":
                uri = str(params.get("uri") or "")
                text = self._read_resource(uri)
                result = {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Método MCP não suportado: {method}"},
                }

            return {"jsonrpc": "2.0", "id": req_id, "result": result}
        except Exception as exc:
            if method == "tools/call":
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": f"Erro: {exc}"}], "isError": True},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(exc)},
            }
