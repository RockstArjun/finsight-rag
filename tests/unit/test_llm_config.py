"""Configuration validation coverage for the provider gateway."""

import pytest

from finsight.llm.config import GatewayConfig, ProviderConfig, load_gateway_config


def test_provider_config_rejects_unknown_provider_and_invalid_timeout():
    with pytest.raises(ValueError, match="Unsupported AI provider"):
        ProviderConfig("nope", "model")
    with pytest.raises(ValueError, match="timeout_seconds"):
        ProviderConfig("ollama", "model", timeout_seconds=0)


def test_gateway_requires_default_and_fallback_provider_config():
    with pytest.raises(ValueError, match="No configuration found"):
        GatewayConfig("openai", {"ollama": ProviderConfig("ollama", "model")})
    with pytest.raises(ValueError, match="fallback_provider"):
        GatewayConfig(
            "ollama", {"ollama": ProviderConfig("ollama", "model")}, fallback_provider="openai"
        )


def test_example_model_configuration_loads_as_ollama_default():
    config = load_gateway_config("configs/models.example.yaml", environ={})
    assert config.default_provider == "ollama"
    assert config.providers["ollama"].model_id == "gemma4:12b-mlx"


def test_gateway_loads_dotenv_without_overwriting_process_environment(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("AI_DEFAULT_PROVIDER=ollama\nGENERATION_MODEL=from-dotenv\n")
    monkeypatch.delenv("GENERATION_MODEL", raising=False)
    monkeypatch.delenv("AI_DEFAULT_PROVIDER", raising=False)
    config_file = tmp_path / "models.yaml"
    config_file.write_text("ollama:\n  generation_model: from-yaml\n")
    config = load_gateway_config(config_file)
    assert config.providers["ollama"].model_id == "from-dotenv"
