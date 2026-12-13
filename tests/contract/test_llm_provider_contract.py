"""Small provider-neutral contract suite shared by real adapters via injected fakes."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from finsight.llm.config import ProviderConfig
from finsight.llm.providers.anthropic import AnthropicProvider
from finsight.llm.providers.gemini import GeminiProvider
from finsight.llm.providers.ollama import OllamaProvider
from finsight.llm.providers.openai import OpenAIProvider
from finsight.llm.types import ChatMessage, ChatRequest, UsageProvenance


class Client:
    """Emulates the minimal provider SDK object surfaces without network access."""

    def __init__(self, provider):
        self.provider = provider
        self.chat = SimpleNamespace(completions=self)
        self.messages = self
        self.models = self

    def invoke(self, messages, **kwargs):
        return SimpleNamespace(
            content="answer",
            response_metadata={"model": "test", "done_reason": "stop"},
            usage_metadata={"input_tokens": 2, "output_tokens": 3},
        )

    def create(self, **kwargs):
        if self.provider == "openai":
            return SimpleNamespace(
                model="test",
                choices=[
                    SimpleNamespace(message=SimpleNamespace(content="answer"), finish_reason="stop")
                ],
                usage=SimpleNamespace(prompt_tokens=2, completion_tokens=3),
            )
        if self.provider == "anthropic":
            return SimpleNamespace(
                model="test",
                content=[SimpleNamespace(type="text", text="answer")],
                stop_reason="stop",
                usage=SimpleNamespace(input_tokens=2, output_tokens=3),
            )
        raise AssertionError("unexpected create call")

    def generate_content(self, **kwargs):
        return SimpleNamespace(
            text="answer",
            candidates=[],
            usage_metadata=SimpleNamespace(prompt_token_count=2, candidates_token_count=3),
        )


@pytest.mark.parametrize(
    ("provider_id", "adapter_type"),
    [
        ("ollama", OllamaProvider),
        ("openai", OpenAIProvider),
        ("anthropic", AnthropicProvider),
        ("gemini", GeminiProvider),
    ],
)
def test_all_provider_adapters_return_shared_contract(provider_id, adapter_type):
    config = ProviderConfig(provider_id, "test", credential_env="DUMMY_API_KEY")
    adapter = adapter_type(config, client=Client(provider_id))
    response = adapter.complete(ChatRequest((ChatMessage("user", "hello"),)))
    assert response.provider_id == provider_id
    assert response.model_id == "test"
    assert response.content == "answer"
    assert response.usage.input_tokens == 2 and response.usage.output_tokens == 3
    assert response.usage.provenance == UsageProvenance.REPORTED


def test_usage_does_not_claim_counts_when_provider_omits_them():
    config = ProviderConfig("gemini", "test")

    class MissingUsageClient(Client):
        def generate_content(self, **kwargs):
            return SimpleNamespace(text="answer", candidates=[], usage_metadata=None)

    response = GeminiProvider(config, client=MissingUsageClient("gemini")).complete(
        ChatRequest((ChatMessage("user", "hello"),))
    )
    assert response.usage.input_tokens is None
    assert response.usage.output_tokens is None
    assert response.usage.provenance == UsageProvenance.UNAVAILABLE
