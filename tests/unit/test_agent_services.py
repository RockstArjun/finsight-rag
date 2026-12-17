from finsight.api import services
from finsight.llm.config import GatewayConfig, ProviderConfig
from finsight.llm.types import ChatResponse
from finsight.runtime.engine import AgentRunStore


class InlineExecutor:
    def submit(self, function):
        function()


class FakeGateway:
    def __init__(self):
        self.request = None

    def complete(self, request, provider_id=None):
        self.request = request
        return ChatResponse("Revenue was 100 [ID evidence-1].", provider_id, "test-model")


def install_agent_service_fakes(monkeypatch, search):
    from finsight.llm import config, gateway

    fake_gateway = FakeGateway()
    fake_config = GatewayConfig(default_provider="ollama", providers={
        "ollama": ProviderConfig(provider_id="ollama", model_id="test-model")
    })
    monkeypatch.setattr(services, "_agent_store", AgentRunStore())
    monkeypatch.setattr(services, "_agent_executor", InlineExecutor())
    monkeypatch.setattr(services, "search", search)
    monkeypatch.setattr(config, "load_gateway_config", lambda: fake_config)
    monkeypatch.setattr(gateway, "create_gateway", lambda _config: fake_gateway)
    monkeypatch.setattr(services, "gateway_provider_catalog", lambda: {"providers": [
        {"provider_id": "ollama", "ready": True, "models": ["test-model"]}
    ]})
    return fake_gateway


def test_agent_service_runs_full_retrieve_calculate_and_synthesis_path(monkeypatch):
    calls = []
    def search(query, mode, top_k, candidate_k, filters):
        calls.append((query, filters))
        return {"results": [{"chunk_id": "evidence-1", "text": "Revenue was 100.", "metadata": {"ticker": filters["ticker"]}}]}
    fake_gateway = install_agent_service_fakes(monkeypatch, search)
    payload = {
        "workflow": "comparison", "query": "Compare reported revenue.",
        "scopes": [{"ticker": "AAA"}, {"ticker": "BBB"}],
        "calculations": [{"tool": "calculate_growth_rate", "start_value": 80, "end_value": 100}],
    }
    result = services.start_agent_run(payload, "service-run-1")
    assert result["status"] == "completed", result.get("trace")
    assert len(result["evidence"]) == 2
    assert result["calculations"][0]["result_percent"] == 25
    assert "[1] AAA" in result["answer"]
    assert calls == [("Compare reported revenue.", {"ticker": "AAA"}), ("Compare reported revenue.", {"ticker": "BBB"})]
    assert "Revenue was 100." in fake_gateway.request.messages[0].content
    assert services.get_agent_run(result["run_id"])["status"] == "completed"
    duplicate = services.start_agent_run(payload, "service-run-1")
    assert duplicate["run_id"] == result["run_id"]
    assert len(calls) == 2


def test_agent_service_converts_tool_failure_to_safe_run_error(monkeypatch):
    def broken_search(*_args):
        raise RuntimeError("private prompt and secret transport detail")
    install_agent_service_fakes(monkeypatch, broken_search)
    result = services.start_agent_run({"workflow": "research", "query": "Revenue?"}, "service-failure")
    assert result["status"] == "failed"
    assert "private prompt" not in result["error"]
    assert result["trace"][-1]["phase"] == "failed"
