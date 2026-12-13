import asyncio
from types import SimpleNamespace

from finsight.llm.config import ProviderConfig
from finsight.llm.providers.gemini import GeminiProvider
from finsight.llm.types import ChatMessage, ChatRequest


def test_gemini_stream_normalizes_chunks_and_terminal_usage():
    class AsyncModels:
        async def generate_content_stream(self, **kwargs):
            async def chunks():
                for text in ["hello", " world"]:
                    yield SimpleNamespace(
                        text=text,
                        usage_metadata=SimpleNamespace(
                            prompt_token_count=2, candidates_token_count=3
                        ),
                    )

            return chunks()

    provider = GeminiProvider(
        ProviderConfig("gemini", "test"),
        client=SimpleNamespace(models=None),
        async_client=SimpleNamespace(models=AsyncModels()),
    )

    async def collect():
        return [
            event async for event in provider.stream(ChatRequest((ChatMessage("user", "test"),)))
        ]

    events = asyncio.run(collect())
    assert [event.text for event in events if event.event_type == "text"] == ["hello", " world"]
    assert events[-1].event_type == "complete"
    assert events[-1].response.usage.total_tokens == 5


def test_openai_stream_normalizes_text_and_final_usage():
    class AsyncCompletions:
        async def create(self, **kwargs):
            async def chunks():
                yield SimpleNamespace(
                    choices=[
                        SimpleNamespace(delta=SimpleNamespace(content="hi"), finish_reason=None)
                    ],
                    usage=None,
                )
                yield SimpleNamespace(
                    choices=[], usage=SimpleNamespace(prompt_tokens=2, completion_tokens=1)
                )

            return chunks()

    from finsight.llm.providers.openai import OpenAIProvider

    provider = OpenAIProvider(
        ProviderConfig("openai", "test"),
        client=object(),
        async_client=SimpleNamespace(chat=SimpleNamespace(completions=AsyncCompletions())),
    )

    async def collect():
        return [
            event async for event in provider.stream(ChatRequest((ChatMessage("user", "test"),)))
        ]

    events = asyncio.run(collect())
    assert [event.text for event in events if event.event_type == "text"] == ["hi"]
    assert events[-1].response.usage.total_tokens == 3


def test_anthropic_stream_normalizes_text_and_final_usage():
    class Manager:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        @property
        def text_stream(self):
            async def chunks():
                yield "hi"

            return chunks()

        async def get_final_message(self):
            return SimpleNamespace(
                stop_reason="end_turn", usage=SimpleNamespace(input_tokens=2, output_tokens=1)
            )

    class Messages:
        def stream(self, **kwargs):
            return Manager()

    from finsight.llm.providers.anthropic import AnthropicProvider

    provider = AnthropicProvider(
        ProviderConfig("anthropic", "test"),
        client=object(),
        async_client=SimpleNamespace(messages=Messages()),
    )

    async def collect():
        return [
            event async for event in provider.stream(ChatRequest((ChatMessage("user", "test"),)))
        ]

    events = asyncio.run(collect())
    assert [event.text for event in events if event.event_type == "text"] == ["hi"]
    assert events[-1].response.usage.total_tokens == 3
