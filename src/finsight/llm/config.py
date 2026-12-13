"""Validated configuration for the chat gateway."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from finsight.llm.types import ErrorCategory, ProviderError

SUPPORTED_PROVIDERS = {"ollama", "openai", "anthropic", "gemini"}


@dataclass(frozen=True)
class ProviderConfig:
    provider_id: str
    model_id: str
    base_url: str | None = None
    credential_env: str | None = None
    timeout_seconds: float = 60.0
    enabled: bool = True

    def __post_init__(self) -> None:
        if self.provider_id not in SUPPORTED_PROVIDERS:
            raise ValueError(f"Unsupported AI provider: {self.provider_id}")
        if not self.model_id.strip():
            raise ValueError("Provider model_id must not be empty")
        if self.timeout_seconds <= 0:
            raise ValueError("Provider timeout_seconds must be positive")


@dataclass(frozen=True)
class GatewayConfig:
    default_provider: str = "ollama"
    providers: dict[str, ProviderConfig] = field(default_factory=dict)
    max_attempts: int = 1
    fallback_provider: str | None = None
    pricing_path: str = "configs/pricing.yaml"

    def __post_init__(self) -> None:
        if self.default_provider not in SUPPORTED_PROVIDERS:
            raise ValueError(f"Unsupported default AI provider: {self.default_provider}")
        if self.max_attempts < 1 or self.max_attempts > 5:
            raise ValueError("max_attempts must be between 1 and 5")
        if self.default_provider not in self.providers:
            raise ValueError(
                f"No configuration found for default provider '{self.default_provider}'"
            )
        if self.fallback_provider:
            if self.fallback_provider not in self.providers:
                raise ValueError("fallback_provider must have a provider configuration")
            if self.fallback_provider == self.default_provider:
                raise ValueError("fallback_provider must differ from the default provider")


def _provider(
    raw: dict[str, Any], provider_id: str, env: dict[str, str] | None = None
) -> ProviderConfig:
    env = os.environ if env is None else env
    env_key = raw.get("api_key_env") or {
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "gemini": "GOOGLE_API_KEY",
    }.get(provider_id)
    model = raw.get("model")
    if provider_id == "ollama":
        model = model or env.get("GENERATION_MODEL", "gemma4:12b-mlx")
    return ProviderConfig(
        provider_id=provider_id,
        model_id=str(model or ""),
        base_url=raw.get("base_url")
        or (env.get("OLLAMA_BASE_URL") if provider_id == "ollama" else None),
        credential_env=env_key,
        timeout_seconds=float(raw.get("timeout_seconds", 60)),
        enabled=bool(raw.get("enabled", True)),
    )


def load_gateway_config(
    path: str | Path = "configs/models.yaml", environ: dict[str, str] | None = None
) -> GatewayConfig:
    """Read YAML defaults and environment overrides without ever reading secret values into config."""
    if environ is None:
        load_dotenv(dotenv_path=Path(".env"), override=False)
        env = os.environ
    else:
        env = environ
    file_data: dict[str, Any] = {}
    config_path = Path(path)
    if config_path.exists():
        try:
            file_data = yaml.safe_load(config_path.read_text()) or {}
        except (OSError, yaml.YAMLError):
            raise ProviderError(
                ErrorCategory.CONFIGURATION, "AI model configuration could not be read."
            ) from None
    ai = file_data.get("ai", {})
    raw_providers = ai.get("providers", {})
    # Maintain compatibility with the original flat Ollama configuration.
    old_ollama = file_data.get("ollama", {})
    providers: dict[str, ProviderConfig] = {}
    for provider_id, raw in raw_providers.items():
        if provider_id not in SUPPORTED_PROVIDERS:
            raise ProviderError(
                ErrorCategory.CONFIGURATION,
                f"Unsupported AI provider in configuration: {provider_id}.",
            )
        if raw.get("enabled", True) or provider_id == "ollama":
            provider_raw = dict(raw)
            if provider_id == "ollama" and env.get("GENERATION_MODEL"):
                provider_raw["model"] = env["GENERATION_MODEL"]
            if provider_id == "ollama" and env.get("OLLAMA_BASE_URL"):
                provider_raw["base_url"] = env["OLLAMA_BASE_URL"]
            providers[provider_id] = _provider(provider_raw, provider_id, env)
    if "ollama" not in providers:
        providers["ollama"] = _provider(
            {
                "model": env.get("GENERATION_MODEL") or old_ollama.get("generation_model"),
                "base_url": env.get("OLLAMA_BASE_URL", "http://localhost:11434"),
            },
            "ollama",
            env,
        )
    # Optional providers can also be configured via environment only.
    for provider_id, variable in (
        ("openai", "OPENAI_MODEL"),
        ("anthropic", "ANTHROPIC_MODEL"),
        ("gemini", "GEMINI_MODEL"),
    ):
        if env.get(variable) and provider_id not in providers:
            providers[provider_id] = _provider({"model": env[variable]}, provider_id, env)
    default_provider = env.get("AI_DEFAULT_PROVIDER", ai.get("default_provider", "ollama")).lower()
    # Re-resolve default provider after env override, so legacy generation_model remains respected.
    if default_provider not in providers and default_provider in SUPPORTED_PROVIDERS:
        model_env = {
            "openai": "OPENAI_MODEL",
            "anthropic": "ANTHROPIC_MODEL",
            "gemini": "GEMINI_MODEL",
        }.get(default_provider)
        providers[default_provider] = _provider(
            {"model": env.get(model_env, "") if model_env else ""}, default_provider, env
        )
    policy = ai.get("policy", {})
    max_attempts = int(env.get("AI_MAX_ATTEMPTS", policy.get("max_attempts", 1)))
    fallback = env.get("AI_FALLBACK_PROVIDER", policy.get("fallback")) or None
    return GatewayConfig(
        default_provider=default_provider,
        providers=providers,
        max_attempts=max_attempts,
        fallback_provider=fallback,
        pricing_path=env.get("AI_PRICING_PATH", "configs/pricing.yaml"),
    )
