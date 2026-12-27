"""Deterministic Dev-Ready Handoff generator (CLAUDE.md, AGENTS.md, specs/, topologically sorted tasks/)."""

from __future__ import annotations

import json
import re
import shutil
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from ..models.project import ProjectState, utc_now_iso


class HandoffTask(BaseModel):
    task_id: str
    story_id: str
    title: str
    specialty: str  # Backend | Frontend | DevOps | AppSec | Fullstack
    priority: str
    story_points: int
    dependencies: list[str] = Field(default_factory=list)
    filename: str
    branch_name: str
    status: str = "pending"  # pending | dry_run | done | failed
    last_provider: str | None = None
    diff_stat: str = ""
    test_exit_code: int | None = None
    output_preview: str = ""
    updated_at: str = Field(default_factory=utc_now_iso)


class HandoffManifest(BaseModel):
    project_id: str
    project_name: str
    generated_at: str = Field(default_factory=utc_now_iso)
    handoff_dir: str
    exported_to_repo: str | None = None
    files: list[str] = Field(default_factory=list)
    tasks: list[HandoffTask] = Field(default_factory=list)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:36] or "task"


def _infer_specialty(title: str, story_id: str) -> str:
    low = f"{story_id} {title}".lower()
    if story_id.upper().startswith("SEC") or any(k in low for k in ("seguran", "pentest", "owasp", "auth", "sandbox", "traversal")):
        return "AppSec"
    if any(k in low for k in ("ui", "prototip", "tela", "frontend", "iframe", "web", "dashboard")):
        return "Frontend"
    if any(k in low for k in ("docker", "ci/cd", "deploy", "vps", "infra", "devops")):
        return "DevOps"
    if any(k in low for k in ("api", "openapi", "sql", "banco", "excel", "planilha", "backend", "finops")):
        return "Backend"
    return "Fullstack"


def _topological_sort_stories(stories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deterministic Kahn's topological sort over story dependencies."""
    by_id = {str(s.get("id")): s for s in stories}
    indeg: dict[str, int] = {sid: 0 for sid in by_id}
    adj: dict[str, list[str]] = defaultdict(list)

    for sid, s in by_id.items():
        for dep in s.get("dependencies") or []:
            d = str(dep)
            if d in by_id and d != sid:
                adj[d].append(sid)
                indeg[sid] += 1

    queue = deque([sid for sid in by_id if indeg[sid] == 0])
    ordered: list[dict[str, Any]] = []
    seen: set[str] = set()
    while queue:
        cur = queue.popleft()
        if cur in seen:
            continue
        seen.add(cur)
        ordered.append(by_id[cur])
        for nxt in adj[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)

    # Append any remaining (cyclic) items deterministically
    for sid, s in by_id.items():
        if sid not in seen:
            ordered.append(s)
    return ordered


def _render_agent_instructions(state: ProjectState, arch: dict[str, Any], sec: dict[str, Any], filename_title: str) -> str:
    stack = arch.get("recommended_stack") or {}
    stack_lines = [f"- **{k}:** {v}" for k, v in stack.items()] or ["- Definir conforme `specs/ARCHITECTURE.md`"]
    adrs = arch.get("adrs") or []
    adr_lines = [f"- **{a.get('id')} ({a.get('title')}):** {a.get('decision')}" for a in adrs]
    sec_lines = [f"- {n}" for n in (arch.get("security_and_nfrs") or [])]
    dec_lines = [f"- [{d.id}] {d.title}: {d.decision}" for d in state.decision_log[-10:]]

    lines = [
        f"# {filename_title} — {state.name}",
        "",
        f"> Gerado deterministicamente pelo **Jarvis** (`{state.id}`).",
        "",
        "## Missão do Produto",
        state.idea.strip(),
        "",
        "## Stack & Arquitetura Aprovada",
        *stack_lines,
        "",
        "## ADRs & Decisões Obrigatórias",
        *(adr_lines or ["- Consulte `06-tech-spec/adrs.md`."]),
        "",
        "## Guardrails de Segurança & Qualidade",
        *(sec_lines or ["- Nunca expor segredos em código ou logs; validar todas as entradas."]),
        "- Executar testes automatizados após cada task antes de abrir PR.",
        "- Trabalhar sempre em branch isolada (`jarvis/task-XX-...`), nunca direto em `main`.",
        "",
        "## Decision Log Recente",
        *(dec_lines or ["- Nenhuma decisão registrada ainda."]),
        "",
        "## Ordem de Execução das Tasks",
        "Siga rigorosamente a ordem topológica definida em `tasks/manifest.json` (`TASK-01`, `TASK-02`, ...), "
        "respeitando `specs/openapi.yaml` e `specs/schema.sql`.",
        "",
    ]
    return "\n".join(lines)


def generate_dev_handoff(
    project_dir: Path,
    state: ProjectState,
    target_repo_dir: Path | None = None,
) -> HandoffManifest:
    """Generate CLAUDE.md, AGENTS.md, specs/, and topologically ordered tasks/ for coding agents."""
    handoff_dir = project_dir / "09-handoff"
    specs_dir = handoff_dir / "specs"
    tasks_dir = handoff_dir / "tasks"
    specs_dir.mkdir(parents=True, exist_ok=True)
    tasks_dir.mkdir(parents=True, exist_ok=True)

    back = (state.stages.get("backlog").approved_output or state.stages.get("backlog").draft_output) if state.stages.get("backlog") else {}
    arch = (state.stages.get("architect").approved_output or state.stages.get("architect").draft_output) if state.stages.get("architect") else {}
    sec = (state.stages.get("security_qa").approved_output or state.stages.get("security_qa").draft_output) if state.stages.get("security_qa") else {}
    back = back or {}
    arch = arch or {}
    sec = sec or {}

    files_written: list[Path] = []

    # 1. CLAUDE.md & AGENTS.md
    claude_md = handoff_dir / "CLAUDE.md"
    claude_md.write_text(_render_agent_instructions(state, arch, sec, "CLAUDE.md"), encoding="utf-8")
    files_written.append(claude_md)

    agents_md = handoff_dir / "AGENTS.md"
    agents_md.write_text(_render_agent_instructions(state, arch, sec, "AGENTS.md"), encoding="utf-8")
    files_written.append(agents_md)

    # 2. Copy key specs & executable contracts into specs/
    copy_sources = [
        (project_dir / "01-discovery" / "discovery.md", specs_dir / "DISCOVERY.md"),
        (project_dir / "06-tech-spec" / "tech-spec.md", specs_dir / "ARCHITECTURE.md"),
        (project_dir / "06-tech-spec" / "openapi.yaml", specs_dir / "openapi.yaml"),
        (project_dir / "06-tech-spec" / "schema.sql", specs_dir / "schema.sql"),
        (project_dir / "07-security-qa" / "security-pentest-qa.md", specs_dir / "SECURITY-QA.md"),
    ]
    for src, dst in copy_sources:
        if src.exists():
            shutil.copy2(src, dst)
            files_written.append(dst)

    # 3. Combine Backlog stories + Security stories and topologically sort
    all_stories = list(back.get("user_stories") or []) + list(sec.get("security_stories") or [])
    ordered_stories = _topological_sort_stories(all_stories)
    qa_cases = sec.get("qa_test_cases") or []

    tasks: list[HandoffTask] = []
    for idx, story in enumerate(ordered_stories, start=1):
        sid = str(story.get("id", f"US-{idx:02d}"))
        title = str(story.get("title", f"Story {sid}"))
        task_id = f"TASK-{idx:02d}"
        slug = _slug(title)
        fname = f"{task_id}-{slug}.md"
        specialty = _infer_specialty(title, sid)
        branch = f"jarvis/{task_id.lower()}-{slug[:22]}"

        linked_qa = [tc for tc in qa_cases if str(tc.get("story_id")) == sid]
        qa_lines = (
            [f"- **{tc.get('id')}** ({tc.get('test_type')}): {tc.get('title')} → Esperado: {tc.get('expected_result')}" for tc in linked_qa]
            if linked_qa
            else ["- Adicionar testes unitários e de integração cobrindo os critérios de aceite acima."]
        )
        ac_lines = [f"- [ ] {ac}" for ac in (story.get("acceptance_criteria") or [])]

        task_md = "\n".join(
            [
                f"# {task_id} — {title}",
                "",
                f"> **Story:** `{sid}` | **Especialidade:** `{specialty}` | **Prioridade:** `{story.get('priority', 'Must')}` | **Pontos:** `{story.get('story_points', 3)}` | **Branch:** `{branch}`",
                "",
                f"**Como** {story.get('as_a', 'usuário')}, **quero** {story.get('i_want', title)}, **para que** {story.get('so_that', 'entregar valor do MVP')}.",
                "",
                f"**Dependências:** {', '.join(story.get('dependencies') or []) or 'Nenhuma'}",
                "",
                "## Critérios de Aceite (BDD)",
                *ac_lines,
                "",
                "## Casos de Teste QA Vinculados",
                *qa_lines,
                "",
                "## Prompt Pronto para Coding Agent (`claude` / `codex` / `gemini`)",
                "```text",
                f"Leia CLAUDE.md/AGENTS.md, specs/ARCHITECTURE.md, specs/openapi.yaml e specs/schema.sql.",
                f"Implemente exclusivamente a {task_id} ({sid}: {title}) na branch `{branch}`.",
                "Garanta que todos os critérios de aceite BDD e casos de teste vinculados passem antes de concluir.",
                "```",
                "",
            ]
        )
        t_path = tasks_dir / fname
        t_path.write_text(task_md, encoding="utf-8")
        files_written.append(t_path)

        tasks.append(
            HandoffTask(
                task_id=task_id,
                story_id=sid,
                title=title,
                specialty=specialty,
                priority=str(story.get("priority", "Must")),
                story_points=int(story.get("story_points", 3)),
                dependencies=[str(d) for d in (story.get("dependencies") or [])],
                filename=f"09-handoff/tasks/{fname}",
                branch_name=branch,
            )
        )

    exported_to: str | None = None
    if target_repo_dir is not None:
        dest_root = target_repo_dir.resolve()
        dest_root.mkdir(parents=True, exist_ok=True)
        shutil.copy2(claude_md, dest_root / "CLAUDE.md")
        shutil.copy2(agents_md, dest_root / "AGENTS.md")
        shutil.copytree(specs_dir, dest_root / "specs", dirs_exist_ok=True)
        shutil.copytree(tasks_dir, dest_root / "tasks", dirs_exist_ok=True)
        exported_to = str(dest_root)

    manifest = HandoffManifest(
        project_id=state.id,
        project_name=state.name,
        handoff_dir="09-handoff",
        exported_to_repo=exported_to,
        files=[p.resolve().relative_to(project_dir.resolve()).as_posix() for p in files_written],
        tasks=tasks,
    )
    manifest_path = tasks_dir / "manifest.json"
    manifest_path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    if target_repo_dir is not None:
        shutil.copy2(manifest_path, target_repo_dir.resolve() / "tasks" / "manifest.json")

    return manifest


def load_handoff_manifest(project_dir: Path) -> HandoffManifest | None:
    manifest_path = project_dir / "09-handoff" / "tasks" / "manifest.json"
    if not manifest_path.exists():
        return None
    return HandoffManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))


def save_handoff_manifest(project_dir: Path, manifest: HandoffManifest) -> None:
    manifest_path = project_dir / "09-handoff" / "tasks" / "manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
