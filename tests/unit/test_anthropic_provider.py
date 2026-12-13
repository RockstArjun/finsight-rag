from types import SimpleNamespace

from finsight.llm.config import ProviderConfig
from finsight.llm.providers.anthropic import AnthropicProvider
from finsight.llm.types import ChatMessage, ChatRequest, UsageProvenance


class AnthropicClient:
    def __init__(self):
        self.messages = self

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            model="claude-test",
            content=[SimpleNamespace(type="text", text="answer")],
            stop_reason="end_turn",
            usage=SimpleNamespace(input_tokens=8, output_tokens=2),
        )


def test_anthropic_adapter_normalizes_system_and_usage():
    client = AnthropicClient()
    adapter = AnthropicProvider(ProviderConfig("anthropic", "claude-test"), client=client)
    response = adapter.complete(
        ChatRequest((ChatMessage("system", "rules"), ChatMessage("user", "hello")))
    )
    assert response.content == "answer" and response.finish_reason == "end_turn"
    assert response.usage.total_tokens == 10
    assert response.usage.provenance == UsageProvenance.REPORTED
    assert client.kwargs["system"] == "rules"
