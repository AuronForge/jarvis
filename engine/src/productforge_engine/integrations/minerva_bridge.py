"""Minerva Bridge — Publishes Jarvis Markdown/HTML artifacts to Minerva as Drafts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, Field

from ..config import EngineSettings
from .ultron_bridge import BridgeStatus


class MinervaPublishResult(BaseModel):
    published: bool
    mode: str  # "minerva" | "fallback"
    portal_url: str | None = None
    published_files: list[str] = Field(default_factory=list)
    message: str


class MinervaBridge:
    """Publishes Jarvis artifacts to Minerva's `/api/mcp` endpoint (SemVer Draft workflow)."""

    def __init__(self, settings: EngineSettings) -> None:
        self.settings = settings

    def status(self) -> BridgeStatus:
        if self.settings.minerva_mode.lower() == "disabled" or not self.settings.minerva_url:
            return BridgeStatus(
                name="minerva",
                mode="disabled",
                available=False,
                detail="Desabilitada por configuração.",
            )
        base = self.settings.minerva_url.rstrip("/")
        try:
            resp = httpx.get(base, timeout=1.5)
            if resp.status_code < 500:
                return BridgeStatus(
                    name="minerva",
                    mode="connected",
                    available=True,
                    detail=f"Minerva online em {base}",
                )
        except Exception:
            pass
        return BridgeStatus(
            name="minerva",
            mode="fallback",
            available=False,
            detail=f"Minerva offline em {base} (inicie a Minerva para publicar em 1 clique; fallback Web UI local + ZIP ativo).",
        )

    async def publish_project_artifacts(
        self,
        project_dir: Path,
        project_id: str,
        project_name: str,
        relative_paths: list[str] | None = None,
    ) -> MinervaPublishResult:
        """Publish Markdown and HTML artifacts to Minerva via MCP Streamable HTTP or REST."""
        if not self.settings.minerva_url or self.settings.minerva_mode.lower() == "disabled":
            return MinervaPublishResult(
                published=False,
                mode="fallback",
                message="Minerva desabilitada. Use a Web UI local ou baixe o pacote ZIP.",
            )

        candidates: list[Path] = []
        if relative_paths:
            for rp in relative_paths:
                p = (project_dir / rp).resolve()
                if p.is_file() and p.suffix.lower() in (".md", ".html"):
                    candidates.append(p)
        else:
            for p in sorted(project_dir.rglob("*")):
                if p.is_file() and ".productforge" not in p.parts and p.suffix.lower() in (".md", ".html"):
                    candidates.append(p)

        base = self.settings.minerva_url.rstrip("/")
        headers: dict[str, str] = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.settings.minerva_api_key:
            headers["Authorization"] = f"Bearer {self.settings.minerva_api_key}"
            headers["x-api-key"] = self.settings.minerva_api_key

        published: list[str] = []
        errors: list[str] = []

        async with httpx.AsyncClient(timeout=15.0) as client:
            for file_path in candidates:
                rel = file_path.relative_to(project_dir).as_posix()
                content = file_path.read_text(encoding="utf-8", errors="replace")
                slug = f"{project_id}-{file_path.stem}".lower().replace("_", "-")
                title = f"{project_name} · {file_path.stem.replace('-', ' ').title()}"
                fmt = "html" if file_path.suffix.lower() == ".html" else "markdown"

                # Call Minerva remote MCP tool (`minerva_publish_artifact` / JSON-RPC)
                rpc_payload: dict[str, Any] = {
                    "jsonrpc": "2.0",
                    "id": slug,
                    "method": "tools/call",
                    "params": {
                        "name": "minerva_publish_artifact",
                        "arguments": {
                            "title": title,
                            "slug": slug,
                            "format": fmt,
                            "content": content,
                            "projectSlug": project_id,
                            "projectName": project_name,
                            "labels": ["jarvis", "auronforge", file_path.parent.name],
                        },
                    },
                }
                try:
                    resp = await client.post(f"{base}/api/mcp", headers=headers, json=rpc_payload)
                    if resp.status_code < 400:
                        published.append(rel)
                    else:
                        errors.append(f"{rel}: HTTP {resp.status_code}")
                except Exception as exc:
                    return MinervaPublishResult(
                        published=False,
                        mode="fallback",
                        message=f"Não foi possível conectar à Minerva em {base} ({exc}). Artefatos permanecem disponíveis localmente.",
                    )

        if published:
            return MinervaPublishResult(
                published=True,
                mode="minerva",
                portal_url=f"{base}/p/{project_id}",
                published_files=published,
                message=f"{len(published)} artefato(s) enviado(s) à Minerva como Rascunho em {base}/p/{project_id}.",
            )

        return MinervaPublishResult(
            published=False,
            mode="fallback",
            message=f"Minerva respondeu com avisos ({'; '.join(errors[:3])}). Verifique MINERVA_API_KEY e se a Minerva está ativa em {base}.",
        )
