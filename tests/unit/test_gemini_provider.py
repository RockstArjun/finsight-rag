from types import SimpleNamespace

from finsight.llm.config import ProviderConfig
from finsight.llm.providers.gemini import GeminiProvider
from finsight.llm.types import ChatMessage, ChatRequest, UsageProvenance


class GeminiClient:
    def __init__(self):
        self.models = self

    def generate_content(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            text="answer",
            candidates=[SimpleNamespace(finish_reason="STOP")],
            usage_metadata=SimpleNamespace(prompt_token_count=6, candidates_token_count=4),
        )


def test_gemini_adapter_normalizes_content_and_usage():
    client = GeminiClient()
    adapter = GeminiProvider(ProviderConfig("gemini", "gemini-test"), client=client)
    response = adapter.complete(
        ChatRequest((ChatMessage("system", "rules"), ChatMessage("user", "hello")))
    )
    assert response.content == "answer" and response.finish_reason == "STOP"
    assert response.usage.total_tokens == 10
    assert response.usage.provenance == UsageProvenance.REPORTED
    assert client.kwargs["config"]["system_instruction"] == "rules"
    assert len(client.kwargs["contents"]) == 1
