import asyncio
import json

from finsight.api import services
from finsight.llm.config import GatewayConfig, ProviderConfig
from finsight.llm.types import ChatResponse, Cost, StreamEvent, Usage


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return json.dumps({"models": [{"name": "qwen:latest", "capabilities": ["completion"]}]}).encode()


class FakeGateway:
    def __init__(self):
        self.request = None

    async def stream(self, request, provider_id=None):
        self.request = request
        yield StreamEvent("text", 1, text="Revenue was 42 [ID evidence-1].")
        yield StreamEvent("complete", 2, response=ChatResponse(
            "", provider_id, "qwen:latest", usage=Usage(), cost=Cost()
        ))


def fake_config():
    return GatewayConfig(
        default_provider="ollama",
        providers={"ollama": ProviderConfig(
            provider_id="ollama", model_id="configured-model", base_url="http://ollama.test"
        )},
    )


def test_provider_catalog_discloses_only_credential_state_and_available_models(monkeypatch):
    from finsight.llm import config as gateway_config

    monkeypatch.setattr(gateway_config, "load_gateway_config", fake_config)
    monkeypatch.setattr("urllib.request.urlopen", lambda *_args, **_kwargs: FakeResponse())
    monkeypatch.setenv("OPENAI_API_KEY", "never-return-this-secret")

    catalog = services.gateway_provider_catalog()

    assert catalog["default_provider"] == "ollama"
    assert catalog["providers"][0]["ready"] is True
    assert "qwen:latest" in catalog["providers"][0]["models"]
    assert "never-return-this-secret" not in json.dumps(catalog)


def test_research_chat_streams_retrieval_context_and_per_request_model(monkeypatch):
    from finsight.llm import config as gateway_config

    monkeypatch.setattr(gateway_config, "load_gateway_config", fake_config)
    monkeypatch.setattr("urllib.request.urlopen", lambda *_args, **_kwargs: FakeResponse())
    monkeypatch.setattr(services, "search", lambda *_args: {
        "status": "ok", "query": "revenue", "mode": "hybrid", "filters": {},
        "results": [{"chunk_id": "evidence-1", "text": "Reported revenue was 42.", "metadata": {"ticker": "ACME"}}],
        "timings_ms": {"retrieval": 8}, "snapshot_id": "test:1",
    })
    gateway = FakeGateway()
    captured_config = {}

    def make_gateway(config):
        captured_config["model"] = config.providers["ollama"].model_id
        return gateway

    monkeypatch.setattr("finsight.llm.gateway.create_gateway", make_gateway)
    events = asyncio.run(collect_events(services.stream_research_chat(
        query="revenue?", provider_id="ollama", model_id="qwen:latest", mode="hybrid",
        filters={}, top_k=6, max_output_tokens=128, deadline_seconds=60,
    )))

    assert [event["type"] for event in events] == ["retrieval", "text", "complete"]
    assert events[0]["evidence"][0]["chunk_id"] == "evidence-1"
    assert "ID evidence-1" in gateway.request.messages[0].content
    assert captured_config["model"] == "qwen:latest"
    assert events[-1]["usage"]["provenance"] == "unavailable"
    assert events[-1]["cost"]["amount"] is None


async def collect_events(stream):
    return [event async for event in stream]


def test_no_evidence_does_not_call_provider(monkeypatch):
    monkeypatch.setattr(services, "search", lambda *_args: {
        "results": [], "timings_ms": {"retrieval": 2}, "snapshot_id": "empty:1",
    })
    events = asyncio.run(collect_events(services.stream_research_chat(
        query="unknown", provider_id="ollama", model_id="qwen:latest", mode="hybrid",
        filters={}, top_k=6, max_output_tokens=128, deadline_seconds=60,
    )))

    assert [event["type"] for event in events] == ["retrieval", "text", "complete"]
    assert events[-1]["finish_reason"] == "no_evidence"
