import pytest

from finsight.runtime.engine import AgentRun, AgentRunStore, AgentRuntime, RunRequest


def evidence_search(query, mode, top_k, filters):
    return {"results": [{"chunk_id": "ev-1", "text": "Revenue was 100.", "metadata": {"ticker": filters.get("ticker", "ACME")}}]}


def answer(query, evidence, calculations, deadline):
    assert evidence
    return "Revenue was 100 [ID ev-1]."


def test_research_workflow_retrieves_synthesizes_and_traces():
    run = AgentRun("r1", RunRequest("research", "What is revenue?"))
    result = AgentRuntime(evidence_search, answer).execute(run)
    assert result["status"] == "completed"
    assert "[1] ACME" in result["answer"]
    assert [step["phase"] for step in result["trace"]] == ["started", "retrieving", "synthesizing", "completed"]


def test_comparison_retrieves_each_scope_independently():
    calls = []
    def search(query, mode, top_k, filters):
        calls.append(filters)
        return {"results": [{"chunk_id": filters["ticker"], "text": "filing evidence", "metadata": filters}]}
    request = RunRequest("comparison", "Compare revenue", scopes=({"ticker": "AAA"}, {"ticker": "BBB"}))
    run = AgentRun("r2", request)
    result = AgentRuntime(search, answer).execute(run)
    assert calls == [{"ticker": "AAA"}, {"ticker": "BBB"}]
    assert [item["chunk_id"] for item in result["evidence"]] == ["AAA", "BBB"]


def test_empty_evidence_abstains_without_calling_model():
    runtime = AgentRuntime(lambda *_: {"results": []}, lambda *_: pytest.fail("must abstain"))
    run = AgentRun("r3", RunRequest("research", "question"))
    assert runtime.execute(run)["status"] == "completed"
    assert "cannot provide" in run.answer
    assert run.trace[-1]["phase"] == "abstained"


def test_run_state_transitions_reject_invalid_or_post_terminal_changes():
    run = AgentRun("state", RunRequest("research", "Revenue?"))
    run.transition("running")
    run.transition("retrieving")
    run.transition("synthesizing")
    run.transition("completed")
    with pytest.raises(ValueError, match="invalid run status transition"):
        run.transition("running")


def test_calculation_tools_are_deterministic_and_server_authorized():
    request = RunRequest("research", "calculate growth", calculations=(
        {"tool": "calculate_growth_rate", "start_value": 100, "end_value": 125},
    ))
    run = AgentRun("r4", request)
    result = AgentRuntime(evidence_search, answer).execute(run)
    assert result["calculations"][0]["result_percent"] == 25
    with pytest.raises(PermissionError):
        RunRequest("research", "x", calculations=({"tool": "web_search"},)).validate()


@pytest.mark.parametrize("invalid_request", [
    RunRequest("comparison", "x"),
    RunRequest("research", "x", top_k=9),
    RunRequest("research", "x", max_steps=13),
    RunRequest("research", "x", deadline_seconds=301),
    RunRequest("research", " "),
])
def test_request_limits_are_validated(invalid_request):
    with pytest.raises(ValueError):
        invalid_request.validate()


@pytest.mark.parametrize("invalid_request", [
    RunRequest("research", "x", scopes=tuple({"ticker": str(i)} for i in range(5))),
    RunRequest("research", "x", top_k=0),
    RunRequest("research", "x", max_steps=0),
    RunRequest("research", "x", deadline_seconds=0),
    RunRequest("invalid", "x"),
    RunRequest("research", "x", calculations=({"tool": "calculate_margin", "numerator": 1},)),
    RunRequest("research", "x", calculations=({"tool": "calculate_growth_rate", "start_value": 1},)),
])
def test_every_request_guard_rejects_invalid_inputs(invalid_request):
    with pytest.raises((ValueError, PermissionError)):
        invalid_request.validate()


def test_step_limit_terminates_before_unbounded_work():
    request = RunRequest("comparison", "x", scopes=({"ticker": "A"}, {"ticker": "B"}), max_steps=1)
    run = AgentRun("r5", request)
    runtime = AgentRuntime(evidence_search, answer)
    with pytest.raises(RuntimeError, match="step limit"):
        runtime.execute(run)


def test_deadline_expires_before_retrieval(monkeypatch):
    from finsight.runtime import engine
    values = iter([1000, 1002])
    monkeypatch.setattr(engine.time, "monotonic", lambda: next(values))
    run = AgentRun("late", RunRequest("research", "x", deadline_seconds=1))
    with pytest.raises(TimeoutError):
        AgentRuntime(evidence_search, answer).execute(run)


def test_cancellation_before_execution_is_observed():
    run = AgentRun("cancelled", RunRequest("research", "x"))
    run.cancel_event.set()
    with pytest.raises(InterruptedError):
        AgentRuntime(evidence_search, answer).execute(run)


def test_cancel_after_retrieval_stops_before_synthesis():
    run = AgentRun("cancel-after-search", RunRequest("research", "x"))
    def retrieve(*args):
        run.cancel_event.set()
        return evidence_search(*args)
    result = AgentRuntime(retrieve, lambda *_: pytest.fail("cancel should prevent synthesis")).execute(run)
    assert result["status"] == "cancelled"


def test_margin_tool_runs_through_the_authorized_dispatcher():
    request = RunRequest("research", "margin", calculations=(
        {"tool": "calculate_margin", "numerator": 40, "denominator": 100},
    ))
    result = AgentRuntime(evidence_search, answer).execute(AgentRun("margin", request))
    assert result["calculations"][0]["result_percent"] == 40


def test_unlisted_tool_cannot_be_dispatched_even_if_called_internally():
    runtime = AgentRuntime(evidence_search, answer)
    with pytest.raises(PermissionError, match="authorized"):
        runtime._invoke_tool("web_search", RunRequest("research", "x"), {})


def test_run_store_idempotency_and_conflict():
    store = AgentRunStore()
    request = RunRequest("research", "x")
    first, created = store.create(request, "key")
    duplicate, created_again = store.create(request, "key")
    assert created and not created_again and first is duplicate
    with pytest.raises(ValueError, match="different request"):
        store.create(RunRequest("research", "different"), "key")
    with pytest.raises(ValueError, match="idempotency key"):
        store.create(request, "")
    with pytest.raises(ValueError, match="idempotency key"):
        store.create(request, "x" * 129)
    assert store.get(first.run_id) is first
    assert store.get("missing") is None


def test_run_store_can_cancel_queued_run():
    store = AgentRunStore()
    run, _ = store.create(RunRequest("research", "x"), "cancel")
    assert store.cancel(run.run_id) is run
    assert run.cancel_event.is_set()
    assert store.cancel("missing") is None
