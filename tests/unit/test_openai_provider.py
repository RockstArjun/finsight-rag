from types import SimpleNamespace

from finsight.llm.config import ProviderConfig
from finsight.llm.providers.openai import OpenAIProvider
from finsight.llm.types import ChatMessage, ChatRequest, UsageProvenance


class OpenAIClient:
    def __init__(self):
        self.chat = SimpleNamespace(completions=self)

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            model="gpt-test",
            choices=[
                SimpleNamespace(message=SimpleNamespace(content="answer"), finish_reason="stop")
            ],
            usage=SimpleNamespace(prompt_tokens=7, completion_tokens=3),
        )


def test_openai_adapter_normalizes_completion_and_usage():
    client = OpenAIClient()
    adapter = OpenAIProvider(ProviderConfig("openai", "gpt-test"), client=client)
    response = adapter.complete(ChatRequest((ChatMessage("user", "hello"),), max_output_tokens=10))
    assert response.content == "answer" and response.finish_reason == "stop"
    assert response.usage.total_tokens == 10
    assert response.usage.provenance == UsageProvenance.REPORTED
    assert client.kwargs["max_tokens"] == 10
