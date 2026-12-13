from __future__ import annotations

import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import pytest

from finsight.llm.config import GatewayConfig, ProviderConfig, load_gateway_config
from finsight.llm.gateway import ChatGateway
from finsight.llm.types import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ErrorCategory,
    ProviderError,
    StreamEvent,
    Usage,
    UsageProvenance,
)


class FakeProvider:
    def __init__(self, provider_id="ollama", model_id="fake", outcomes=None, chunks=None):
        self.provider_id, self.model_id = provider_id, model_id
        self.outcomes = list(outcomes or [ChatResponse("ok", provider_id, model_id)])
        self.chunks = chunks or [
            StreamEvent("text", 1, text="ok"),
            StreamEvent("complete", 2, response=ChatResponse("", provider_id, model_id)),
        ]
        self.calls = 0

    def complete(self, request):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    async def stream(self, request):
        for event in self.chunks:
            yield event


def config(max_attempts=1, fallback=None):
    providers = {"ollama": ProviderConfig("ollama", "test-model")}
    if fallback:
        providers[fallback] = ProviderConfig(fallback, "test-fallback")
    return GatewayConfig(
        "ollama",
        providers,
        max_attempts=max_attempts,
        fallback_provider=fallback,
        pricing_path="/no/pricing.yaml",
    )


def request(deadline=None):
    return ChatRequest((ChatMessage("user", "hello"),), deadline_seconds=deadline)


def test_load_gateway_config_keeps_local_defaults_and_old_env_overrides(tmp_path):
    path = tmp_path / "models.yaml"
    path.write_text("ollama:\n  generation_model: old-model\n")
    loaded = load_gateway_config(
        path, {"GENERATION_MODEL": "env-model", "OLLAMA_BASE_URL": "http://local:11434"}
    )
    assert loaded.default_provider == "ollama"
    assert loaded.providers["ollama"].model_id == "env-model"
    assert loaded.providers["ollama"].base_url == "http://local:11434"


@pytest.mark.parametrize("kwargs", [{"max_attempts": 0}, {"max_attempts": 6}])
def test_gateway_config_rejects_unbounded_attempt_values(kwargs):
    with pytest.raises(ValueError):
        GatewayConfig("ollama", {"ollama": ProviderConfig("ollama", "model")}, **kwargs)


def test_gateway_normalizes_response_and_usage_metadata():
    usage = Usage(3, 5, provenance=UsageProvenance.REPORTED)
    fake = FakeProvider(outcomes=[ChatResponse("hello", "ollama", "m", "stop", usage)])
    result = ChatGateway(config(), {"ollama": fake}).complete(request())
    assert (result.content, result.provider_id, result.model_id, result.finish_reason) == (
        "hello",
        "ollama",
        "m",
        "stop",
    )
    assert (result.usage.input_tokens, result.usage.output_tokens, result.usage.total_tokens) == (
        3,
        5,
        8,
    )
    assert result.usage.provenance == UsageProvenance.REPORTED
    assert len(result.attempts) == 1 and result.attempts[0].outcome == "success"


def test_gateway_does_not_fallback_for_non_retryable_error():
    primary = FakeProvider(
        outcomes=[ProviderError(ErrorCategory.AUTHENTICATION, "bad key", retryable=False)]
    )
    fallback = FakeProvider("openai", "backup")
    cfg = config(fallback="openai")
    gateway = ChatGateway(cfg, {"ollama": primary, "openai": fallback})
    with pytest.raises(ProviderError):
        gateway.complete(request())
    assert fallback.calls == 0


def test_gateway_retries_transient_failure_within_bound():
    primary = FakeProvider(
        outcomes=[
            ProviderError(ErrorCategory.UNAVAILABLE, "unavailable", retryable=True),
            ChatResponse("ok", "ollama", "m"),
        ]
    )
    result = ChatGateway(config(max_attempts=2), {"ollama": primary}).complete(request())
    assert primary.calls == 2
    assert len(result.attempts) == 2


def test_gateway_avoids_retry_after_uncertain_timeout():
    primary = FakeProvider(
        outcomes=[
            ProviderError(ErrorCategory.TIMEOUT, "timeout", retryable=True, uncertain_outcome=True),
            ChatResponse("ok", "ollama", "m"),
        ]
    )
    gateway = ChatGateway(config(max_attempts=3), {"ollama": primary})
    with pytest.raises(ProviderError):
        gateway.complete(request())
    assert primary.calls == 1


def test_sync_gateway_enforces_request_deadline():
    class Slow(FakeProvider):
        def complete(self, req):
            time.sleep(0.03)
            return ChatResponse("too late", "ollama", "m")

    gateway = ChatGateway(config(), {"ollama": Slow()})
    started = time.monotonic()
    with pytest.raises(ProviderError) as error:
        gateway.complete(request(deadline=0.005))
    assert error.value.category == ErrorCategory.TIMEOUT
    assert time.monotonic() - started < 0.025


def test_lazy_provider_initialization_is_safe_under_concurrency(monkeypatch):
    import finsight.llm.gateway as gateway_module

    count = 0
    lock = Lock()

    def build_provider(provider_config):
        nonlocal count
        with lock:
            count += 1
        time.sleep(0.005)

        class EchoProvider:
            provider_id = "ollama"
            model_id = "model"

            def complete(self, req):
                return ChatResponse("ok", "ollama", "model")

            async def stream(self, req):
                yield StreamEvent("complete", 1, response=ChatResponse("", "ollama", "model"))

        return EchoProvider()

    monkeypatch.setattr(gateway_module, "_provider", build_provider)
    gateway = ChatGateway(config())
    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = list(pool.map(lambda _: gateway.complete(request()), range(8)))
    assert count == 1
    assert len(responses) == 8


def test_stream_yields_order_and_completion_metadata():
    fake = FakeProvider()
    gateway = ChatGateway(config(), {"ollama": fake})
    events = asyncio.run(_collect(gateway.stream(request())))
    assert [event.event_type for event in events] == ["text", "complete"]
    assert [event.sequence for event in events] == [1, 2]
    assert events[-1].response.attempts[0].outcome == "success"


async def _collect(stream):
    return [event async for event in stream]


def test_stream_uses_fallback_only_before_first_text():
    failed = FakeProvider(
        chunks=[
            StreamEvent(
                "error", 1, error=ProviderError(ErrorCategory.UNAVAILABLE, "fail", retryable=True)
            )
        ]
    )
    backup = FakeProvider("openai", "backup")
    cfg = config(fallback="openai")
    events = asyncio.run(
        _collect(ChatGateway(cfg, {"ollama": failed, "openai": backup}).stream(request()))
    )
    assert [event.text for event in events if event.event_type == "text"] == ["ok"]
    assert events[-1].response.provider_id == "openai"


def test_stream_does_not_fallback_after_partial_output():
    failed = FakeProvider(
        chunks=[
            StreamEvent("text", 1, text="partial"),
            StreamEvent(
                "error", 2, error=ProviderError(ErrorCategory.UNAVAILABLE, "fail", retryable=True)
            ),
        ]
    )
    backup = FakeProvider("openai", "backup")
    cfg = config(fallback="openai")
    events = asyncio.run(
        _collect(ChatGateway(cfg, {"ollama": failed, "openai": backup}).stream(request()))
    )
    assert [event.text for event in events if event.event_type == "text"] == ["partial"]
    assert events[-1].event_type == "error"
    assert backup.calls == 0


def test_stream_timeout_emits_error_without_restart():
    class Slow(FakeProvider):
        async def stream(self, req):
            await asyncio.sleep(0.02)
            yield StreamEvent("text", 1, text="late")

    fake = Slow()
    events = asyncio.run(
        _collect(ChatGateway(config(), {"ollama": fake}).stream(request(deadline=0.001)))
    )
    assert events[-1].event_type == "error"
