"""HTTP API adapters for Gemini, OpenAI, and Anthropic."""

from __future__ import annotations

import json
import time

import httpx

from .base import LLMProvider, LLMRequest, LLMResponse, ProviderError, ProviderStatus


def _augment_json_instruction(system_prompt: str, json_schema: dict | None) -> str:
    if not json_schema:
        return system_prompt
    schema_str = json.dumps(json_schema, ensure_ascii=False)
    return (
        f"{system_prompt}\n\n"
        "IMPORTANT OUTPUT CONTRACT:\n"
        "Return ONLY a single valid JSON object conforming strictly to this JSON Schema. "
        "Do NOT wrap in markdown explanations or commentary outside JSON.\n"
        f"JSON Schema:\n{schema_str}"
    )


class GeminiAPIProvider(LLMProvider):
    provider_id = "api:gemini"
    kind = "api"

    def __init__(self, api_key: str | None, default_model: str = "gemini-2.5-flash") -> None:
        self.api_key = api_key
        self.default_model = default_model

    def status(self) -> ProviderStatus:
        if self.api_key:
            return ProviderStatus(
                provider_id=self.provider_id,
                kind=self.kind,
                available=True,
                detail="GEMINI_API_KEY configurada",
                default_model=self.default_model,
            )
        return ProviderStatus(
            provider_id=self.provider_id,
            kind=self.kind,
            available=False,
            detail="Defina GEMINI_API_KEY no .env ou ambiente",
            default_model=self.default_model,
        )

    async def generate(self, request: LLMRequest) -> LLMResponse:
        if not self.api_key:
            raise ProviderError("GEMINI_API_KEY não configurada.")
        model = request.model or self.default_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        system_text = _augment_json_instruction(request.system_prompt, request.json_schema)

        gen_config: dict = {"temperature": request.temperature}
        if request.json_schema:
            gen_config["responseMimeType"] = "application/json"

        payload = {
            "systemInstruction": {"parts": [{"text": system_text}]},
            "contents": [{"role": "user", "parts": [{"text": request.user_prompt}]}],
            "generationConfig": gen_config,
        }

        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=request.timeout_seconds) as client:
            resp = await client.post(url, params={"key": self.api_key}, json=payload)
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        if resp.status_code >= 400:
            raise ProviderError(f"Gemini API HTTP {resp.status_code}: {resp.text[:500]}")

        data = resp.json()
        try:
            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts)
        except (KeyError, IndexError) as exc:
            raise ProviderError(f"Resposta inesperada da Gemini API: {str(data)[:400]}") from exc

        return LLMResponse(
            content=text,
            provider=self.provider_id,
            model=model,
            duration_ms=elapsed_ms,
            usage=data.get("usageMetadata"),
        )


class OpenAIAPIProvider(LLMProvider):
    provider_id = "api:openai"
    kind = "api"

    def __init__(self, api_key: str | None, default_model: str = "gpt-4o-mini") -> None:
        self.api_key = api_key
        self.default_model = default_model

    def status(self) -> ProviderStatus:
        if self.api_key:
            return ProviderStatus(
                provider_id=self.provider_id,
                kind=self.kind,
                available=True,
                detail="OPENAI_API_KEY configurada",
                default_model=self.default_model,
            )
        return ProviderStatus(
            provider_id=self.provider_id,
            kind=self.kind,
            available=False,
            detail="Defina OPENAI_API_KEY no .env ou ambiente",
            default_model=self.default_model,
        )

    async def generate(self, request: LLMRequest) -> LLMResponse:
        if not self.api_key:
            raise ProviderError("OPENAI_API_KEY não configurada.")
        model = request.model or self.default_model
        system_text = _augment_json_instruction(request.system_prompt, request.json_schema)

        payload: dict = {
            "model": model,
            "temperature": request.temperature,
            "messages": [
                {"role": "system", "content": system_text},
                {"role": "user", "content": request.user_prompt},
            ],
        }
        if request.json_schema:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=request.timeout_seconds) as client:
            resp = await client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        if resp.status_code >= 400:
            raise ProviderError(f"OpenAI API HTTP {resp.status_code}: {resp.text[:500]}")

        data = resp.json()
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise ProviderError(f"Resposta inesperada da OpenAI API: {str(data)[:400]}") from exc

        return LLMResponse(
            content=text,
            provider=self.provider_id,
            model=model,
            duration_ms=elapsed_ms,
            usage=data.get("usage"),
        )


class AnthropicAPIProvider(LLMProvider):
    provider_id = "api:anthropic"
    kind = "api"

    def __init__(self, api_key: str | None, default_model: str = "claude-3-5-sonnet-latest") -> None:
        self.api_key = api_key
        self.default_model = default_model

    def status(self) -> ProviderStatus:
        if self.api_key:
            return ProviderStatus(
                provider_id=self.provider_id,
                kind=self.kind,
                available=True,
                detail="ANTHROPIC_API_KEY configurada",
                default_model=self.default_model,
            )
        return ProviderStatus(
            provider_id=self.provider_id,
            kind=self.kind,
            available=False,
            detail="Defina ANTHROPIC_API_KEY no .env ou ambiente",
            default_model=self.default_model,
        )

    async def generate(self, request: LLMRequest) -> LLMResponse:
        if not self.api_key:
            raise ProviderError("ANTHROPIC_API_KEY não configurada.")
        model = request.model or self.default_model
        system_text = _augment_json_instruction(request.system_prompt, request.json_schema)

        payload = {
            "model": model,
            "max_tokens": 8192,
            "temperature": request.temperature,
            "system": system_text,
            "messages": [{"role": "user", "content": request.user_prompt}],
        }
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=request.timeout_seconds) as client:
            resp = await client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        if resp.status_code >= 400:
            raise ProviderError(f"Anthropic API HTTP {resp.status_code}: {resp.text[:500]}")

        data = resp.json()
        blocks = data.get("content", [])
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        if not text:
            raise ProviderError(f"Resposta vazia da Anthropic API: {str(data)[:400]}")

        return LLMResponse(
            content=text,
            provider=self.provider_id,
            model=model,
            duration_ms=elapsed_ms,
            usage=data.get("usage"),
        )
