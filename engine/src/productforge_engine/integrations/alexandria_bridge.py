"""Alexandria Bridge (Second Brain / Knowledge Bases) with local knowledge/ fallback."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel

from ..config import EngineSettings
from .ultron_bridge import BridgeStatus


class KnowledgeBaseInfo(BaseModel):
    id: str
    title: str
    source: str  # "alexandria" | "local"
    summary: str
    size_bytes: int = 0


class AlexandriaBridge:
    """Fetches domain/company Knowledge Bases from Alexandria or local `knowledge/` fallback."""

    def __init__(self, settings: EngineSettings) -> None:
        self.settings = settings
        self.knowledge_dir: Path = settings.knowledge_dir
        self.knowledge_dir.mkdir(parents=True, exist_ok=True)

    def status(self) -> BridgeStatus:
        mode = self.settings.alexandria_mode.lower()
        if mode == "disabled":
            return BridgeStatus(
                name="alexandria",
                mode="disabled",
                available=False,
                detail="Desabilitada por configuração.",
            )
        if self.settings.alexandria_api_url:
            try:
                resp = httpx.get(f"{self.settings.alexandria_api_url.rstrip('/')}/health", timeout=1.5)
                if resp.status_code < 400:
                    return BridgeStatus(
                        name="alexandria",
                        mode="connected",
                        available=True,
                        detail=f"Conectada em {self.settings.alexandria_api_url}",
                    )
            except Exception:
                pass
        local_count = len(self._list_local_kbs())
        return BridgeStatus(
            name="alexandria",
            mode="fallback",
            available=True,
            detail=f"Fallback local ativo em {self.knowledge_dir} ({local_count} base(s)). Defina ALEXANDRIA_API_URL quando disponível.",
        )

    def _list_local_kbs(self) -> list[KnowledgeBaseInfo]:
        items: list[KnowledgeBaseInfo] = []
        if not self.knowledge_dir.exists():
            return items
        for path in sorted(self.knowledge_dir.iterdir()):
            if not path.is_file() or path.suffix.lower() not in (".md", ".txt"):
                continue
            text = path.read_text(encoding="utf-8", errors="replace").strip()
            first_line = next((ln.lstrip("# ").strip() for ln in text.splitlines() if ln.strip()), path.stem)
            items.append(
                KnowledgeBaseInfo(
                    id=path.stem,
                    title=first_line,
                    source="local",
                    summary=" ".join(text.split())[:180],
                    size_bytes=path.stat().st_size,
                )
            )
        return items

    def list_knowledge_bases(self) -> list[KnowledgeBaseInfo]:
        items = self._list_local_kbs()
        if self.settings.alexandria_api_url and self.settings.alexandria_mode.lower() != "disabled":
            try:
                headers = {}
                if self.settings.alexandria_api_key:
                    headers["Authorization"] = f"Bearer {self.settings.alexandria_api_key}"
                resp = httpx.get(
                    f"{self.settings.alexandria_api_url.rstrip('/')}/api/knowledge-bases",
                    headers=headers,
                    timeout=3.0,
                )
                if resp.status_code < 400:
                    for kb in resp.json():
                        items.append(
                            KnowledgeBaseInfo(
                                id=str(kb.get("id")),
                                title=str(kb.get("title") or kb.get("name") or kb.get("id")),
                                source="alexandria",
                                summary=str(kb.get("description") or ""),
                            )
                        )
            except Exception:
                pass
        return items

    def build_kb_prompt_block(self, kb_ids: list[str], max_chars_each: int = 3000) -> str:
        if not kb_ids:
            return ""
        blocks: list[str] = ["KNOWLEDGE BASES DA ALEXANDRIA / EMPRESA (CITE COMO [KB-XX] QUANDO APLICÁVEL):"]
        for idx, kb_id in enumerate(kb_ids, start=1):
            local_md = self.knowledge_dir / f"{kb_id}.md"
            local_txt = self.knowledge_dir / f"{kb_id}.txt"
            target = local_md if local_md.exists() else (local_txt if local_txt.exists() else None)
            if target:
                content = target.read_text(encoding="utf-8", errors="replace")[:max_chars_each]
                blocks.append(f"### [KB-{idx:02d}] {kb_id}\n{content}")
        return "\n\n".join(blocks) if len(blocks) > 1 else ""
