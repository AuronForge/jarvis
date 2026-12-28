"""Configuration loader for Jarvis Core Engine."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class ProjectProviderConfig(BaseModel):
    """Per-project provider routing, role overrides, token budget, and squad toggles."""

    default_provider: str = Field(default="cli:claude")
    fallback_provider: str | None = Field(default=None)
    stage_providers: dict[str, str] = Field(default_factory=dict)
    role_providers: dict[str, str] = Field(default_factory=dict)  # author | reviewer | vision | advisor
    models: dict[str, str] = Field(default_factory=dict)
    enable_cross_review: bool = Field(default=True)
    token_budget_warning: int = Field(default=250_000)
    alexandria_kbs: list[str] = Field(default_factory=list)

    def resolve_provider(self, stage: str, role: str | None = None) -> str:
        """Resolve provider priority: explicit role -> stage -> default."""
        if role and role in self.role_providers:
            return self.role_providers[role]
        return self.stage_providers.get(stage, self.default_provider)

    def resolve_model(self, provider_id: str) -> str | None:
        return self.models.get(provider_id)


class EngineSettings(BaseModel):
    """Runtime settings for Jarvis Engine and optional external bridges."""

    host: str = Field(default="127.0.0.1")
    port: int = Field(default=8765)
    workspaces_dir: Path = Field(default_factory=lambda: Path("./workspaces"))
    skills_dir: Path = Field(default_factory=lambda: Path("./skills"))
    playbooks_dir: Path = Field(default_factory=lambda: Path("./playbooks"))
    knowledge_dir: Path = Field(default_factory=lambda: Path("./knowledge"))
    enable_local_clis: bool = Field(default=True)
    default_provider: str = Field(default="cli:claude")
    fallback_provider: str | None = Field(default=None)
    gemini_api_key: str | None = Field(default=None)
    openai_api_key: str | None = Field(default=None)
    anthropic_api_key: str | None = Field(default=None)
    gemini_model: str = Field(default="gemini-2.5-flash")
    openai_model: str = Field(default="gpt-4o-mini")
    anthropic_model: str = Field(default="claude-3-5-sonnet-latest")
    web_dist_dir: Path | None = Field(default=None)

    # AuronForge Ecosystem Bridges (auto | enabled | disabled)
    ultron_mode: str = Field(default="auto")
    ultron_api_url: str | None = Field(default=None)
    alexandria_mode: str = Field(default="auto")
    alexandria_api_url: str | None = Field(default=None)
    alexandria_api_key: str | None = Field(default=None)
    minerva_mode: str = Field(default="auto")
    minerva_url: str | None = Field(default="http://localhost:3000")
    minerva_api_key: str | None = Field(default=None)

    # Onda 4: Auth (local | otp), Team, MCP API Key & BYOK Master Secret
    auth_mode: str = Field(default="local")
    admin_email: str = Field(default="admin@auronforge.local")
    master_secret: str = Field(default="jarvis-local-dev-master-secret-change-in-prod")
    expose_dev_otp: bool = Field(default=True)
    mcp_api_key: str | None = Field(default=None)

    @classmethod
    def from_env(cls, base_dir: Path | None = None) -> "EngineSettings":
        root = (base_dir or Path.cwd()).resolve()
        if not (root / "skills").exists() and (root.parent / "skills").exists():
            root = root.parent.resolve()

        def _resolve_dir(env_key: str, default_rel: str) -> Path:
            val = os.getenv(env_key)
            p = Path(val) if val else (root / default_rel)
            return p.resolve() if p.is_absolute() else (root / p).resolve()

        candidate_web_dirs = [
            root / "packages" / "web" / "dist",
            root.parent / "packages" / "web" / "dist",
        ]
        web_dist = next((p.resolve() for p in candidate_web_dirs if p.exists()), None)

        return cls(
            host=os.getenv("PF_ENGINE_HOST", "127.0.0.1"),
            port=int(os.getenv("PF_ENGINE_PORT", "8765")),
            workspaces_dir=_resolve_dir("PF_WORKSPACES_DIR", "workspaces"),
            skills_dir=_resolve_dir("JARVIS_SKILLS_DIR", "skills"),
            playbooks_dir=_resolve_dir("JARVIS_PLAYBOOKS_DIR", "playbooks"),
            knowledge_dir=_resolve_dir("JARVIS_KNOWLEDGE_DIR", "knowledge"),
            enable_local_clis=os.getenv("PF_ENABLE_LOCAL_CLIS", "true").lower() in ("1", "true", "yes"),
            default_provider=os.getenv("PF_DEFAULT_PROVIDER", "cli:claude"),
            fallback_provider=os.getenv("PF_FALLBACK_PROVIDER") or None,
            gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
            openai_api_key=os.getenv("OPENAI_API_KEY") or None,
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY") or None,
            gemini_model=os.getenv("PF_GEMINI_MODEL", "gemini-2.5-flash"),
            openai_model=os.getenv("PF_OPENAI_MODEL", "gpt-4o-mini"),
            anthropic_model=os.getenv("PF_ANTHROPIC_MODEL", "claude-3-5-sonnet-latest"),
            web_dist_dir=web_dist,
            ultron_mode=os.getenv("JARVIS_ULTRON_MODE", "auto"),
            ultron_api_url=os.getenv("ULTRON_API_URL") or None,
            alexandria_mode=os.getenv("JARVIS_ALEXANDRIA_MODE", "auto"),
            alexandria_api_url=os.getenv("ALEXANDRIA_API_URL") or None,
            alexandria_api_key=os.getenv("ALEXANDRIA_API_KEY") or None,
            minerva_mode=os.getenv("JARVIS_MINERVA_MODE", "auto"),
            minerva_url=os.getenv("MINERVA_URL", "http://localhost:3000") or None,
            minerva_api_key=os.getenv("MINERVA_API_KEY") or None,
            auth_mode=os.getenv("JARVIS_AUTH_MODE", "local"),
            admin_email=os.getenv("JARVIS_ADMIN_EMAIL", "admin@auronforge.local"),
            master_secret=os.getenv("JARVIS_MASTER_SECRET", "jarvis-local-dev-master-secret-change-in-prod"),
            expose_dev_otp=os.getenv("JARVIS_EXPOSE_DEV_OTP", "true").lower() in ("1", "true", "yes"),
            mcp_api_key=os.getenv("JARVIS_MCP_API_KEY") or None,
        )

    def default_provider_config(self) -> ProjectProviderConfig:
        return ProjectProviderConfig(
            default_provider=self.default_provider,
            fallback_provider=self.fallback_provider,
            models={
                "api:gemini": self.gemini_model,
                "api:openai": self.openai_model,
                "api:anthropic": self.anthropic_model,
            },
        )


def load_yaml_config(path: Path, fallback: ProjectProviderConfig) -> ProjectProviderConfig:
    if not path.exists():
        return fallback.model_copy(deep=True)
    raw: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    merged = fallback.model_dump()
    for key in (
        "default_provider",
        "fallback_provider",
        "enable_cross_review",
        "token_budget_warning",
        "alexandria_kbs",
    ):
        if key in raw and raw[key] is not None:
            merged[key] = raw[key]
    for map_key in ("stage_providers", "role_providers", "models"):
        if isinstance(raw.get(map_key), dict):
            merged[map_key] = {**merged[map_key], **raw[map_key]}
    return ProjectProviderConfig.model_validate(merged)


def save_yaml_config(path: Path, config: ProjectProviderConfig) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(config.model_dump(exclude_none=True), sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
