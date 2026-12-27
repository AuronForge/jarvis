"""Tests for structured JSON extraction and auto-repair retry loop."""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from productforge_engine.orchestrator.validator import extract_json_object, generate_structured
from productforge_engine.providers.base import LLMProvider, LLMRequest, LLMResponse, ProviderStatus


class _SampleModel(BaseModel):
    title: str
    score: int


class _FlakyCLIProvider(LLMProvider):
    provider_id = "cli:flaky"
    kind = "cli"

    def __init__(self) -> None:
        self.calls = 0

    def status(self) -> ProviderStatus:
        return ProviderStatus(provider_id=self.provider_id, kind="cli", available=True, detail="ok")

    async def generate(self, request: LLMRequest) -> LLMResponse:
        self.calls += 1
        if self.calls == 1:
            # Simulates noisy CLI banner + invalid field type
            return LLMResponse(
                content='INFO: running cli...\n```json\n{"title": "Teste", "score": "not-an-int"}\n```',
                provider=self.provider_id,
                model="test",
                duration_ms=5,
            )
        return LLMResponse(
            content='{"title": "Teste Reparado", "score": 95}',
            provider=self.provider_id,
            model="test",
            duration_ms=5,
        )


def test_extract_json_handles_cli_noise_and_fences() -> None:
    raw = 'WARNING: minor notice\n```json\n{"title": "Ok", "score": 10}\n```\nDone.'
    assert extract_json_object(raw) == {"title": "Ok", "score": 10}


def test_extract_json_handles_raw_braces_with_prefix() -> None:
    raw = 'Banner text before payload {"title": "Braces", "score": 7} trailing text'
    assert extract_json_object(raw) == {"title": "Braces", "score": 7}


@pytest.mark.asyncio
async def test_generate_structured_auto_repairs_validation_error() -> None:
    provider = _FlakyCLIProvider()
    req = LLMRequest(system_prompt="sys", user_prompt="usr")
    result, resp = await generate_structured(provider, req, _SampleModel, max_repairs=2)
    assert provider.calls == 2
    assert result.title == "Teste Reparado"
    assert result.score == 95
    assert resp.provider == "cli:flaky"
