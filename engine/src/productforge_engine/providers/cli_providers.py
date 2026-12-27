"""Local AI CLI adapters (claude, gemini, codex) with Windows-safe execution."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .base import LLMProvider, LLMRequest, LLMResponse, ProviderError, ProviderStatus


def resolve_cli_executable(binary_name: str) -> str | None:
    """Resolve CLI binary safely across Windows, macOS, and Linux.

    On Windows, prefer `.cmd` or `.exe` over `.ps1` to avoid PowerShell
    ExecutionPolicy errors when invoking npm-installed shims.
    """
    if os.name == "nt":
        for candidate in (f"{binary_name}.cmd", f"{binary_name}.exe", f"{binary_name}.bat", binary_name):
            found = shutil.which(candidate)
            if found and not found.lower().endswith(".ps1"):
                return found
    return shutil.which(binary_name)


def _compose_stdin_prompt(request: LLMRequest) -> str:
    sections = [
        "=== SYSTEM INSTRUCTIONS ===",
        request.system_prompt.strip(),
    ]
    if request.json_schema:
        sections.extend(
            [
                "",
                "=== STRICT JSON OUTPUT CONTRACT ===",
                "Return ONLY a single valid JSON object matching the schema below.",
                "Do not add prose before or after the JSON object.",
                json.dumps(request.json_schema, ensure_ascii=False),
            ]
        )
    sections.extend(["", "=== USER TASK ===", request.user_prompt.strip()])
    return "\n".join(sections)


async def _run_subprocess(cmd: list[str], stdin_text: str, timeout_seconds: int) -> tuple[int, str, str]:
    """Run a CLI command in a worker thread to stay compatible with Windows event loops."""

    def _exec() -> tuple[int, str, str]:
        proc = subprocess.run(
            cmd,
            input=stdin_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            shell=False,
        )
        return proc.returncode, proc.stdout, proc.stderr

    try:
        return await asyncio.to_thread(_exec)
    except subprocess.TimeoutExpired as exc:
        raise ProviderError(f"CLI excedeu timeout de {timeout_seconds}s: {' '.join(cmd)}") from exc
    except OSError as exc:
        raise ProviderError(f"Falha ao executar CLI {' '.join(cmd)}: {exc}") from exc


class BaseCLIProvider(LLMProvider):
    kind = "cli"
    binary_name: str

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def status(self) -> ProviderStatus:
        if not self.enabled:
            return ProviderStatus(
                provider_id=self.provider_id,
                kind=self.kind,
                available=False,
                detail="CLIs locais desabilitados (PF_ENABLE_LOCAL_CLIS=false)",
            )
        exe = resolve_cli_executable(self.binary_name)
        if exe:
            return ProviderStatus(
                provider_id=self.provider_id,
                kind=self.kind,
                available=True,
                detail=f"Detectado em {exe}",
                default_model="cli-default",
            )
        return ProviderStatus(
            provider_id=self.provider_id,
            kind=self.kind,
            available=False,
            detail=f"Binário '{self.binary_name}' não encontrado no PATH",
        )

    def _require_executable(self) -> str:
        if not self.enabled:
            raise ProviderError(f"Provedor {self.provider_id} desabilitado neste ambiente.")
        exe = resolve_cli_executable(self.binary_name)
        if not exe:
            raise ProviderError(f"CLI '{self.binary_name}' não encontrado no PATH.")
        return exe


class ClaudeCLIProvider(BaseCLIProvider):
    provider_id = "cli:claude"
    binary_name = "claude"

    async def generate(self, request: LLMRequest) -> LLMResponse:
        exe = self._require_executable()
        cmd = [exe, "-p", "--output-format", "json"]
        if request.model:
            cmd.extend(["--model", request.model])

        stdin_prompt = _compose_stdin_prompt(request)
        start = time.perf_counter()
        rc, stdout, stderr = await _run_subprocess(cmd, stdin_prompt, request.timeout_seconds)
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        if rc != 0 and not stdout.strip():
            raise ProviderError(f"Claude CLI falhou (exit {rc}): {stderr.strip()[:500]}")

        content = stdout.strip()
        usage = None
        # Claude Code `--output-format json` wraps output in {"result": "...", ...}
        try:
            envelope = json.loads(content)
            if isinstance(envelope, dict) and "result" in envelope:
                content = str(envelope["result"])
                usage = envelope.get("usage")
        except json.JSONDecodeError:
            pass

        return LLMResponse(
            content=content,
            provider=self.provider_id,
            model=request.model or "claude-cli-default",
            duration_ms=elapsed_ms,
            usage=usage,
            raw_stderr=stderr.strip() or None,
        )


class GeminiCLIProvider(BaseCLIProvider):
    provider_id = "cli:gemini"
    binary_name = "gemini"

    async def generate(self, request: LLMRequest) -> LLMResponse:
        exe = self._require_executable()
        cmd = [exe, "-p", "", "--output-format", "json"]
        if request.model:
            cmd.extend(["--model", request.model])

        stdin_prompt = _compose_stdin_prompt(request)
        start = time.perf_counter()
        rc, stdout, stderr = await _run_subprocess(cmd, stdin_prompt, request.timeout_seconds)
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        if rc != 0 and not stdout.strip():
            raise ProviderError(f"Gemini CLI falhou (exit {rc}): {stderr.strip()[:500]}")

        content = stdout.strip()
        usage = None
        try:
            envelope = json.loads(content)
            if isinstance(envelope, dict):
                if "response" in envelope:
                    content = str(envelope["response"])
                elif "result" in envelope:
                    content = str(envelope["result"])
                usage = envelope.get("stats") or envelope.get("usage")
        except json.JSONDecodeError:
            pass

        return LLMResponse(
            content=content,
            provider=self.provider_id,
            model=request.model or "gemini-cli-default",
            duration_ms=elapsed_ms,
            usage=usage,
            raw_stderr=stderr.strip() or None,
        )


class CodexCLIProvider(BaseCLIProvider):
    provider_id = "cli:codex"
    binary_name = "codex"

    async def generate(self, request: LLMRequest) -> LLMResponse:
        exe = self._require_executable()
        stdin_prompt = _compose_stdin_prompt(request)

        with tempfile.NamedTemporaryFile(prefix="pf_codex_", suffix=".txt", delete=False) as tmp:
            out_path = Path(tmp.name)

        try:
            cmd = [exe, "exec", "--output-last-message", str(out_path)]
            if request.model:
                cmd.extend(["--model", request.model])
            cmd.append("-")

            start = time.perf_counter()
            rc, stdout, stderr = await _run_subprocess(cmd, stdin_prompt, request.timeout_seconds)
            elapsed_ms = int((time.perf_counter() - start) * 1000)

            file_content = out_path.read_text(encoding="utf-8", errors="replace").strip() if out_path.exists() else ""
            content = file_content or stdout.strip()
            if rc != 0 and not content:
                raise ProviderError(f"Codex CLI falhou (exit {rc}): {stderr.strip()[:500]}")

            return LLMResponse(
                content=content,
                provider=self.provider_id,
                model=request.model or "codex-cli-default",
                duration_ms=elapsed_ms,
                raw_stderr=stderr.strip() or None,
            )
        finally:
            out_path.unlink(missing_ok=True)
