"""Provider factory, health diagnostics (`doctor`), and live BYOK integration."""

from __future__ import annotations

from ..config import EngineSettings
from ..security.byok import BYOKVault
from .api_providers import AnthropicAPIProvider, GeminiAPIProvider, OpenAIAPIProvider
from .base import LLMProvider, ProviderError, ProviderStatus
from .cli_providers import ClaudeCLIProvider, CodexCLIProvider, GeminiCLIProvider
from .mock_provider import MockDemoProvider


class ProviderRegistry:
    """Holds all configured API (env + BYOK Vault), CLI, and Mock providers."""

    def __init__(self, settings: EngineSettings, byok_vault: BYOKVault | None = None) -> None:
        self.settings = settings
        self.byok_vault = byok_vault
        self._providers: dict[str, LLMProvider] = {}
        self.refresh_api_keys()

    def refresh_api_keys(self) -> None:
        """Rebuild API providers merging environment keys with encrypted BYOK Vault keys."""
        gemini_key = (self.byok_vault.get_key("api:gemini") if self.byok_vault else None) or self.settings.gemini_api_key
        openai_key = (self.byok_vault.get_key("api:openai") if self.byok_vault else None) or self.settings.openai_api_key
        anthropic_key = (self.byok_vault.get_key("api:anthropic") if self.byok_vault else None) or self.settings.anthropic_api_key

        self._providers = {
            "cli:claude": ClaudeCLIProvider(enabled=self.settings.enable_local_clis),
            "cli:gemini": GeminiCLIProvider(enabled=self.settings.enable_local_clis),
            "cli:codex": CodexCLIProvider(enabled=self.settings.enable_local_clis),
            "api:gemini": GeminiAPIProvider(gemini_key, self.settings.gemini_model),
            "api:openai": OpenAIAPIProvider(openai_key, self.settings.openai_model),
            "api:anthropic": AnthropicAPIProvider(anthropic_key, self.settings.anthropic_model),
            "mock:demo": MockDemoProvider(),
        }

    def list_statuses(self) -> list[ProviderStatus]:
        return [provider.status() for provider in self._providers.values()]

    def get(self, provider_id: str) -> LLMProvider:
        provider = self._providers.get(provider_id)
        if not provider:
            available = ", ".join(self._providers.keys())
            raise ProviderError(f"Provedor desconhecido '{provider_id}'. Disponíveis: {available}")
        return provider

    def first_available(self, preferred: str | None = None) -> str:
        if preferred and preferred in self._providers and self._providers[preferred].status().available:
            return preferred
        for pid in ("cli:claude", "cli:gemini", "cli:codex", "api:gemini", "api:openai", "api:anthropic"):
            if self._providers[pid].status().available:
                return pid
        return "mock:demo"
