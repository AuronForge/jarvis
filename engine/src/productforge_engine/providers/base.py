"""Base interfaces for all ProductForge LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class LLMRequest(BaseModel):
    """Normalized request sent to any API or CLI provider."""

    system_prompt: str
    user_prompt: str
    model: str | None = None
    json_schema: dict[str, Any] | None = None
    schema_name: str | None = None
    temperature: float = 0.2
    timeout_seconds: int = 240
    metadata: dict[str, Any] = Field(default_factory=dict)


class LLMResponse(BaseModel):
    """Normalized response returned by any provider."""

    content: str
    provider: str
    model: str
    duration_ms: int
    usage: dict[str, Any] | None = None
    raw_stderr: str | None = None


class ProviderStatus(BaseModel):
    """Health/availability report for `pf doctor` and Settings UI."""

    provider_id: str
    kind: str  # "api" | "cli" | "mock"
    available: bool
    detail: str
    default_model: str | None = None


class ProviderError(RuntimeError):
    """Raised when an AI provider fails to execute or return output."""


class LLMProvider(ABC):
    """Unified contract for API-based and local CLI-based providers."""

    provider_id: str
    kind: str

    @abstractmethod
    def status(self) -> ProviderStatus:
        """Report whether this provider is configured and ready."""

    @abstractmethod
    async def generate(self, request: LLMRequest) -> LLMResponse:
        """Run a prompt and return the model output."""
