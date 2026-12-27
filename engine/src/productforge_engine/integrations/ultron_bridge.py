"""Ultron Bridge (Operational Memory, Meta-Harness Routing & Quality Gate) with local fallback."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import BaseModel

from ..config import EngineSettings


class BridgeStatus(BaseModel):
    name: str
    mode: str  # connected | fallback | disabled
    available: bool
    detail: str


class UltronBridge:
    """Connects Jarvis to Ultron when available, falling back cleanly to local SQLite/auditor."""

    def __init__(self, settings: EngineSettings) -> None:
        self.settings = settings

    def status(self) -> BridgeStatus:
        mode = self.settings.ultron_mode.lower()
        if mode == "disabled":
            return BridgeStatus(
                name="ultron",
                mode="disabled",
                available=False,
                detail="Desabilitado por configuração (JARVIS_ULTRON_MODE=disabled) — usando fallback local.",
            )
        if self.settings.ultron_api_url:
            try:
                resp = httpx.get(f"{self.settings.ultron_api_url.rstrip('/')}/health", timeout=1.5)
                if resp.status_code < 400:
                    return BridgeStatus(
                        name="ultron",
                        mode="connected",
                        available=True,
                        detail=f"Conectado em {self.settings.ultron_api_url}",
                    )
            except Exception:
                pass
        return BridgeStatus(
            name="ultron",
            mode="fallback",
            available=False,
            detail="Modo standalone local ativo (SQLite + auditor determinístico). Defina ULTRON_API_URL para sincronizar.",
        )

    async def sync_decision(self, project_id: str, entry: dict[str, Any]) -> bool:
        if not self.settings.ultron_api_url or self.settings.ultron_mode.lower() == "disabled":
            return False
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.post(
                    f"{self.settings.ultron_api_url.rstrip('/')}/api/decisions",
                    json={"project_id": project_id, **entry},
                )
            return resp.status_code < 400
        except Exception:
            return False

    async def sync_checkpoint(self, project_id: str, stage: str, step: str, summary: str) -> bool:
        if not self.settings.ultron_api_url or self.settings.ultron_mode.lower() == "disabled":
            return False
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.post(
                    f"{self.settings.ultron_api_url.rstrip('/')}/api/checkpoints",
                    json={"project_id": project_id, "stage": stage, "step": step, "summary": summary},
                )
            return resp.status_code < 400
        except Exception:
            return False
