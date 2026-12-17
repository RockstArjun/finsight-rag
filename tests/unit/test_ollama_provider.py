import asyncio
from types import SimpleNamespace

import pytest

from finsight.llm.config import ProviderConfig
from finsight.llm.providers.ollama import OllamaProvider
from finsight.llm.types import ChatMessage, ChatRequest, ProviderError, UsageProvenance


class FakeClient:
    def __init__(self, response=None, error=None):
        self.response, self.error, self.sent = response, error, None

    def invoke(self, messages, **kwargs):
        self.sent = messages
        self.kwargs = kwargs
        if self.error:
            raise self.error
        return self.response


def test_ollama_provider_maps_langchain_response():
    result = SimpleNamespace(
        content="answer",
        response_metadata={"model": "gemma", "done_reason": "stop"},
        usage_metadata={"input_tokens": 10, "output_tokens": 4},
    )
    client = FakeClient(result)
    provider = OllamaProvider(ProviderConfig("ollama", "gemma"), client)
    response = provider.complete(
        ChatRequest(
            (ChatMessage("user", "question"),),
            temperature=0,
            max_output_tokens=20,
            stop=("END",),
        )
    )
    assert response.content == "answer" and response.model_id == "gemma"
    assert response.usage.total_tokens == 14
    assert response.usage.provenance == UsageProvenance.REPORTED
    assert client.sent[0].type == "human"
    assert client.kwargs["think"] is False
    assert client.kwargs["options"] == {"temperature": 0, "num_predict": 20, "stop": ["END"]}


def test_ollama_provider_sanitizes_raw_exception():
    provider = OllamaProvider(
        ProviderConfig("ollama", "gemma"), FakeClient(error=RuntimeError("secret prompt canary"))
    )
    with pytest.raises(ProviderError) as error:
        provider.complete(ChatRequest((ChatMessage("user", "question"),)))
    assert "secret prompt" not in str(error.value)


def test_ollama_stream_disables_reasoning_and_preserves_generation_options():
    class StreamingClient(FakeClient):
        async def astream(self, messages, **kwargs):
            self.sent = messages
            self.kwargs = kwargs
            yield SimpleNamespace(content="Ready")

    client = StreamingClient()
    provider = OllamaProvider(ProviderConfig("ollama", "qwen"), client)

    async def collect():
        return [
            event
            async for event in provider.stream(
                ChatRequest((ChatMessage("user", "question"),), max_output_tokens=20)
            )
        ]

    events = asyncio.run(collect())
    assert [event.text for event in events if event.event_type == "text"] == ["Ready"]
    assert client.kwargs == {"think": False, "options": {"num_predict": 20}}
