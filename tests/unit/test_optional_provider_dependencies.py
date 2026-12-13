import builtins

import pytest

from finsight.llm.config import ProviderConfig
from finsight.llm.gateway import _provider
from finsight.llm.types import ProviderError


@pytest.mark.parametrize("provider", ["openai", "anthropic", "gemini"])
def test_cloud_provider_requires_credential_before_constructing_sdk(monkeypatch, provider):
    env = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GOOGLE_API_KEY"}
    monkeypatch.delenv(env[provider], raising=False)
    with pytest.raises(ProviderError) as error:
        _provider(ProviderConfig(provider, "test-model", credential_env=env[provider]))
    assert env[provider] in str(error.value)


@pytest.mark.parametrize(
    ("provider", "module", "key"),
    [
        ("openai", "openai", "OPENAI_API_KEY"),
        ("anthropic", "anthropic", "ANTHROPIC_API_KEY"),
        ("gemini", "google", "GOOGLE_API_KEY"),
    ],
)
def test_missing_optional_sdk_has_install_instruction(monkeypatch, provider, module, key):
    original_import = builtins.__import__
    monkeypatch.setenv(key, "fake-key")

    def blocked_import(name, *args, **kwargs):
        if name == module:
            raise ImportError("simulated missing SDK")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked_import)
    with pytest.raises(ProviderError, match="Install the .* extra"):
        _provider(ProviderConfig(provider, "test-model", credential_env=key))
