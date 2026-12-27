"""Multimodal source ingestion and [SRC-XX] citation builder for Jarvis Context Hub."""

from __future__ import annotations

import base64
import json
import mimetypes
import re
from pathlib import Path
from typing import Any

import httpx
from docx import Document as DocxDocument
from pydantic import BaseModel, Field
from pypdf import PdfReader

from ..config import EngineSettings
from ..models.project import utc_now_iso
from ..security.byok import BYOKVault


class SourceDocument(BaseModel):
    """A single ingested context source referenced by [SRC-XX]."""

    id: str
    filename: str
    kind: str  # pdf | docx | text | image | audio | other
    size_bytes: int
    extracted_text: str
    summary: str
    user_notes: str = ""
    stored_path: str
    created_at: str = Field(default_factory=utc_now_iso)


def _classify_source(ext: str) -> str:
    ext = ext.lower()
    if ext == ".pdf":
        return "pdf"
    if ext == ".docx":
        return "docx"
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
        return "image"
    if ext in (".mp3", ".wav", ".m4a", ".ogg", ".flac"):
        return "audio"
    if ext in (".md", ".txt", ".csv", ".json", ".yaml", ".yml", ".vtt", ".srt"):
        return "text"
    return "other"


def _extract_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages: list[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        txt = (page.extract_text() or "").strip()
        if txt:
            pages.append(f"[p.{idx}]\n{txt}")
    return "\n\n".join(pages).strip()


def _extract_docx(path: Path) -> str:
    doc = DocxDocument(str(path))
    parts: list[str] = []
    for p in doc.paragraphs:
        if p.text.strip():
            parts.append(p.text.strip())
    for table in doc.tables:
        rows = []
        for row in table.rows:
            rows.append(" | ".join(cell.text.strip().replace("\n", " ") for cell in row.cells))
        if rows:
            parts.append("\n".join(rows))
    return "\n\n".join(parts).strip()


async def _analyze_image_with_gemini(path: Path, api_key: str, model: str) -> str | None:
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Analise esta imagem (print de tela, rascunho ou fluxograma) para engenharia de produto. "
                            "Liste de forma estruturada: 1) Tipo de tela/fluxo, 2) Componentes visíveis, "
                            "3) Fluxos/ações do usuário e 4) Requisitos implícitos."
                        )
                    },
                    {"inlineData": {"mimeType": mime, "data": b64}},
                ],
            }
        ]
    }
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            resp = await client.post(url, params={"key": api_key}, json=payload)
        if resp.status_code < 400:
            data = resp.json()
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts).strip()
    except Exception:
        return None
    return None


async def _analyze_image_with_openai(path: Path, api_key: str, model: str) -> str | None:
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Analise esta imagem (print de tela, rascunho ou fluxograma) para engenharia de produto. "
                            "Liste de forma estruturada: 1) Tipo de tela/fluxo, 2) Componentes visíveis, "
                            "3) Fluxos/ações do usuário e 4) Requisitos implícitos."
                        ),
                    },
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                ],
            }
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            resp = await client.post(url, headers={"Authorization": f"Bearer {api_key}"}, json=payload)
        if resp.status_code < 400:
            data = resp.json()
            return str(data["choices"][0]["message"]["content"]).strip()
    except Exception:
        return None
    return None


async def _transcribe_audio_with_gemini(path: Path, api_key: str, model: str) -> str | None:
    mime, _ = mimetypes.guess_type(str(path))
    if not mime:
        ext = path.suffix.lower()
        mime = {
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".m4a": "audio/mp4",
            ".ogg": "audio/ogg",
            ".flac": "audio/flac",
        }.get(ext, "audio/mpeg")
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Transcreva este áudio de reunião/briefing de produto em português e ao final liste: "
                            "1) Principais dores e requisitos mencionados, 2) Decisões tomadas e 3) Próximos passos."
                        )
                    },
                    {"inlineData": {"mimeType": mime, "data": b64}},
                ],
            }
        ]
    }
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            resp = await client.post(url, params={"key": api_key}, json=payload)
        if resp.status_code < 400:
            data = resp.json()
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts).strip()
    except Exception:
        return None
    return None


async def _transcribe_audio_with_openai(path: Path, api_key: str) -> str | None:
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "audio/mpeg"
    url = "https://api.openai.com/v1/audio/transcriptions"
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            resp = await client.post(
                url,
                headers={"Authorization": f"Bearer {api_key}"},
                files={"file": (path.name, path.read_bytes(), mime)},
                data={"model": "whisper-1"},
            )
        if resp.status_code < 400:
            data = resp.json()
            text = str(data.get("text") or "").strip()
            return text or None
    except Exception:
        return None
    return None


class ContextHub:
    """Stores and extracts project sources (PDF, DOCX, transcripts, images, audio)."""

    def __init__(self, settings: EngineSettings, byok_vault: BYOKVault | None = None) -> None:
        self.settings = settings
        self.byok_vault = byok_vault

    def _resolve_api_key(self, provider_id: str) -> str | None:
        if self.byok_vault is not None:
            key = self.byok_vault.get_key(provider_id)
            if key:
                return key
        if provider_id == "api:gemini":
            return self.settings.gemini_api_key
        if provider_id == "api:openai":
            return self.settings.openai_api_key
        return None

    def _sources_dir(self, project_dir: Path) -> Path:
        d = project_dir / ".productforge" / "sources"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _index_path(self, project_dir: Path) -> Path:
        return self._sources_dir(project_dir) / "sources_index.json"

    def list_sources(self, project_dir: Path) -> list[SourceDocument]:
        idx = self._index_path(project_dir)
        if not idx.exists():
            return []
        raw = json.loads(idx.read_text(encoding="utf-8"))
        return [SourceDocument.model_validate(item) for item in raw]

    def _save_sources(self, project_dir: Path, sources: list[SourceDocument]) -> None:
        self._index_path(project_dir).write_text(
            json.dumps([s.model_dump() for s in sources], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    async def ingest_bytes(
        self,
        project_dir: Path,
        filename: str,
        content: bytes,
        user_notes: str = "",
    ) -> SourceDocument:
        sources = self.list_sources(project_dir)
        src_id = f"SRC-{len(sources) + 1:02d}"
        safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", Path(filename).name) or "anexo.bin"
        target = self._sources_dir(project_dir) / f"{src_id}_{safe_name}"
        target.write_bytes(content)

        kind = _classify_source(target.suffix)
        extracted = ""

        if kind == "pdf":
            try:
                extracted = _extract_pdf(target)
            except Exception as exc:
                extracted = f"[Falha na extração automática de PDF: {exc}]"
        elif kind == "docx":
            try:
                extracted = _extract_docx(target)
            except Exception as exc:
                extracted = f"[Falha na extração automática de DOCX: {exc}]"
        elif kind == "text":
            extracted = content.decode("utf-8", errors="replace").strip()
        elif kind == "image":
            gemini_key = self._resolve_api_key("api:gemini")
            openai_key = self._resolve_api_key("api:openai")
            if gemini_key:
                vision_text = await _analyze_image_with_gemini(target, gemini_key, self.settings.gemini_model)
                if vision_text:
                    extracted = vision_text
            if not extracted and openai_key:
                vision_text = await _analyze_image_with_openai(target, openai_key, self.settings.openai_model)
                if vision_text:
                    extracted = vision_text
            if not extracted:
                extracted = (
                    f"[Imagem/Rascunho '{safe_name}' anexado ({len(content)} bytes). "
                    "Configure api:gemini ou api:openai no .env ou Cofre BYOK para análise visual automática, ou adicione notas descritivas.]"
                )
        elif kind == "audio":
            gemini_key = self._resolve_api_key("api:gemini")
            openai_key = self._resolve_api_key("api:openai")
            if gemini_key:
                transcript = await _transcribe_audio_with_gemini(target, gemini_key, self.settings.gemini_model)
                if transcript:
                    extracted = f"[Transcrição automática via Gemini Audio]\n{transcript}"
            if not extracted and openai_key:
                transcript = await _transcribe_audio_with_openai(target, openai_key)
                if transcript:
                    extracted = f"[Transcrição automática via OpenAI Whisper]\n{transcript}"
            if not extracted:
                extracted = (
                    f"[Áudio de reunião '{safe_name}' anexado ({len(content)} bytes). "
                    "Configure api:gemini ou api:openai no .env ou Cofre BYOK para transcrição automática, ou adicione notas de reunião.]"
                )
        else:
            extracted = content.decode("utf-8", errors="replace")[:4000]

        if user_notes.strip():
            extracted = f"Notas do usuário:\n{user_notes.strip()}\n\n{extracted}".strip()

        clean_summary = " ".join(extracted.split())[:260]
        if len(extracted) > 260:
            clean_summary += "..."

        doc = SourceDocument(
            id=src_id,
            filename=safe_name,
            kind=kind,
            size_bytes=len(content),
            extracted_text=extracted[:24_000],
            summary=clean_summary or f"Arquivo {safe_name} ({kind})",
            user_notes=user_notes.strip(),
            stored_path=target.name,
        )
        sources.append(doc)
        self._save_sources(project_dir, sources)
        return doc

    def delete_source(self, project_dir: Path, source_id: str) -> bool:
        sources = self.list_sources(project_dir)
        kept: list[SourceDocument] = []
        removed = False
        for s in sources:
            if s.id == source_id:
                removed = True
                (self._sources_dir(project_dir) / s.stored_path).unlink(missing_ok=True)
            else:
                kept.append(s)
        if removed:
            self._save_sources(project_dir, kept)
        return removed

    def format_for_prompt(self, project_dir: Path, max_chars_per_source: int = 3500) -> str:
        sources = self.list_sources(project_dir)
        if not sources:
            return ""
        blocks = ["INSUMOS ANEXADOS AO PROJETO (CITE COMO [SRC-XX] QUANDO APLICÁVEL):"]
        for s in sources:
            excerpt = s.extracted_text[:max_chars_per_source]
            blocks.append(f"### [{s.id}] {s.filename} ({s.kind})\n{excerpt}")
        return "\n\n".join(blocks)
