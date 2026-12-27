"""Safe, opt-in Assisted Coding Agent Orchestrator executing approved TASK-XX on isolated branches."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

from pydantic import BaseModel

from ..models.project import utc_now_iso
from ..providers.base import LLMRequest
from ..providers.registry import ProviderRegistry
from .generator import load_handoff_manifest, save_handoff_manifest


class CodingTaskExecutionResult(BaseModel):
    task_id: str
    branch_name: str
    provider: str
    dry_run: bool
    status: str  # dry_run | done | failed
    command_preview: str
    output_preview: str
    diff_stat: str = ""
    test_exit_code: int | None = None
    message: str


def _run_git(repo_dir: Path, args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


async def execute_coding_task(
    project_dir: Path,
    task_id: str,
    providers: ProviderRegistry,
    provider_id: str = "cli:claude",
    target_repo_path: str | None = None,
    test_command: str | None = None,
    dry_run: bool = True,
) -> CodingTaskExecutionResult:
    """Execute or dry-run a single Dev-Ready TASK-XX using a Coding Agent on an isolated git branch."""
    manifest = load_handoff_manifest(project_dir)
    if not manifest:
        raise ValueError("Gere o pacote Dev-Ready Handoff antes de executar uma task.")

    task = next((t for t in manifest.tasks if t.task_id.upper() == task_id.upper()), None)
    if not task:
        raise FileNotFoundError(f"Task '{task_id}' não encontrada em tasks/manifest.json.")

    task_md_path = project_dir / task.filename
    task_prompt = task_md_path.read_text(encoding="utf-8") if task_md_path.exists() else task.title
    repo_display = target_repo_path or manifest.exported_to_repo or str(project_dir / "09-handoff")
    cmd_preview = f"git checkout -B {task.branch_name} && {provider_id} < {task.filename}" + (
        f" && {test_command}" if test_command else ""
    )

    if dry_run:
        task.status = "dry_run"
        task.last_provider = provider_id
        task.output_preview = f"[DRY-RUN] Pronto para executar {task.task_id} ({task.specialty}) na branch {task.branch_name}."
        task.updated_at = utc_now_iso()
        save_handoff_manifest(project_dir, manifest)
        return CodingTaskExecutionResult(
            task_id=task.task_id,
            branch_name=task.branch_name,
            provider=provider_id,
            dry_run=True,
            status="dry_run",
            command_preview=cmd_preview,
            output_preview=task_prompt[:1200],
            message=f"Simulação (dry-run) concluída para {task.task_id}. Defina dry_run=false e target_repo_path para executar na branch {task.branch_name}.",
        )

    # Real execution mode: requires explicit target directory & available provider
    if not target_repo_path:
        raise ValueError("Informe target_repo_path para execução real (dry_run=false).")
    repo_dir = Path(target_repo_path).resolve()
    if not repo_dir.exists():
        raise FileNotFoundError(f"Repositório alvo não encontrado: {repo_dir}")

    provider = providers.get(provider_id)
    if not provider.status().available:
        raise RuntimeError(f"Provedor '{provider_id}' indisponível: {provider.status().detail}")

    # Isolate work on a dedicated git branch if git repo
    if (repo_dir / ".git").exists():
        rc, _, err = await asyncio.to_thread(_run_git, repo_dir, ["checkout", "-B", task.branch_name])
        if rc != 0:
            raise RuntimeError(f"Falha ao criar/trocar para branch isolada '{task.branch_name}': {err}")

    req = LLMRequest(
        system_prompt=(
            f"Você é o especialista {task.specialty} executando a task aprovada {task.task_id} "
            f"no repositório {repo_dir} na branch isolada {task.branch_name}. "
            "Implemente apenas o escopo desta task respeitando CLAUDE.md e os critérios de aceite BDD."
        ),
        user_prompt=task_prompt,
        metadata={"task": "coding_task", "task_id": task.task_id, "project_name": manifest.project_name},
    )
    resp = await provider.generate(req)

    test_exit: int | None = None
    if test_command:
        proc = await asyncio.to_thread(
            subprocess.run,
            test_command,
            cwd=str(repo_dir),
            shell=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
        )
        test_exit = proc.returncode

    diff_stat = ""
    if (repo_dir / ".git").exists():
        _, diff_stat, _ = await asyncio.to_thread(_run_git, repo_dir, ["diff", "--stat"])

    status = "done" if (test_exit is None or test_exit == 0) else "failed"
    task.status = status
    task.last_provider = provider_id
    task.diff_stat = diff_stat
    task.test_exit_code = test_exit
    task.output_preview = resp.content[:1200]
    task.updated_at = utc_now_iso()
    save_handoff_manifest(project_dir, manifest)

    return CodingTaskExecutionResult(
        task_id=task.task_id,
        branch_name=task.branch_name,
        provider=provider_id,
        dry_run=False,
        status=status,
        command_preview=cmd_preview,
        output_preview=resp.content[:1200],
        diff_stat=diff_stat,
        test_exit_code=test_exit,
        message=f"Task {task.task_id} finalizada com status '{status}' na branch {task.branch_name} ({repo_display}).",
    )
