import asyncio

import pytest

from finsight.api import routes, services


def test_search_route_returns_typed_retrieval_payload(monkeypatch):
    monkeypatch.setattr(
        services,
        "search",
        lambda *args: {
            "status": "ok",
            "query": "revenue",
            "mode": "hybrid",
            "filters": {},
            "results": [
                {
                    "chunk_id": "c1",
                    "text": "Revenue evidence",
                    "metadata": {"ticker": "AAPL"},
                    "dense_rank": 1,
                }
            ],
            "timings_ms": {"retrieval": 2.0},
            "snapshot_id": "s1",
        },
    )
    from finsight.api.schemas import SearchRequest

    result = routes.retrieval_search(SearchRequest(query="revenue"))
    assert result.results[0].chunk_id == "c1"
    assert result.snapshot_id == "s1"


def test_evaluation_status_is_explicitly_unjudged(monkeypatch):
    monkeypatch.setattr(
        services,
        "evaluation_status",
        lambda: {
            "dataset_version": "seed-v1",
            "query_count": 13,
            "judged_query_count": 0,
            "evidence_judgment_count": 0,
            "quality_metrics_available": False,
            "message": "Evidence metrics unavailable.",
        },
    )
    result = routes.evaluation_status()
    assert result.quality_metrics_available is False


def test_review_and_evaluation_routes_are_available(monkeypatch):
    from finsight.api.schemas import EvaluationRunRequest, JudgmentRequest

    monkeypatch.setattr(services, "evaluation_queries", lambda: [{
        "id": "q1", "question": "Revenue?", "category": "table", "filters": {},
        "judgment_status": "unreviewed", "qrel_count": 0, "draft_qrel_count": 0,
    }])
    monkeypatch.setattr(services, "evaluation_query_candidates", lambda *args: {
        "status": "ok", "query": "Revenue?", "mode": "hybrid", "filters": {},
        "results": [], "timings_ms": {"retrieval": 2}, "snapshot_id": "s1",
    })
    monkeypatch.setattr(services, "save_evaluation_judgments", lambda *args, **kwargs: {
        "id": "q1", "judgment_status": "reviewed_evidence", "qrel_count": 1,
        "draft_qrel_count": 1, "judgment_updated_at": "2026-12-15T00:00:00Z",
    })
    monkeypatch.setattr(services, "start_evaluation", lambda modes, depth: {
        "job_id": "job-1", "status": "queued", "modes": modes,
        "progress": {"completed": 0, "total": 0},
    })
    monkeypatch.setattr(services, "evaluation_job_status", lambda: {
        "job_id": "job-1", "status": "running", "modes": ["hybrid"],
        "progress": {"completed": 1, "total": 13},
    })

    assert routes.evaluation_queries()[0]["id"] == "q1"
    assert routes.evaluation_query_candidates("q1")["snapshot_id"] == "s1"
    judgment = routes.save_evaluation_judgments(
        "q1", JudgmentRequest(evidence_grades={"e1": 3}, complete=True)
    )
    assert judgment["judgment_status"] == "reviewed_evidence"
    job = routes.start_evaluation(EvaluationRunRequest(modes=["hybrid"]))
    assert job["status"] == "queued"
    assert routes.evaluation_job_status()["progress"] == {"completed": 1, "total": 13}


def test_evaluation_run_rejects_duplicate_modes(monkeypatch):
    from fastapi import HTTPException

    from finsight.api.schemas import EvaluationRunRequest

    with pytest.raises(HTTPException) as exc:
        routes.start_evaluation(EvaluationRunRequest(modes=["hybrid", "hybrid"]))
    assert exc.value.status_code == 422


def test_gateway_stream_route_uses_event_stream_transport(monkeypatch):
    from finsight.api.schemas import ResearchChatRequest

    async def fake_stream(**_kwargs):
        yield {"type": "text", "text": "chunk"}

    monkeypatch.setattr(services, "stream_research_chat", fake_stream)
    response = asyncio.run(routes.gateway_chat_stream(ResearchChatRequest(
        query="revenue?", provider_id="ollama", model_id="qwen:latest",
    )))
    body = asyncio.run(collect_body(response.body_iterator))

    assert response.media_type == "text/event-stream"
    assert "data: {\"type\": \"text\", \"text\": \"chunk\"}" in body


def test_health_route_includes_agent_run_store(monkeypatch):
    monkeypatch.setattr(
        services,
        "health",
        lambda: {
            "status": "ok",
            "qdrant": "connected",
            "collection": "finsight_filings",
            "corpus_count": 100,
            "bm25": "loaded",
            "snapshot_id": "s1",
            "agent_run_store": "postgres",
        },
    )
    result = routes.health()
    assert result.agent_run_store == "postgres"


async def collect_body(iterator):
    return "".join([chunk.decode() if isinstance(chunk, bytes) else chunk async for chunk in iterator])


def test_evaluation_candidates_returns_actionable_ollama_503(monkeypatch):
    from fastapi import HTTPException

    def raise_ollama(*_args, **_kwargs):
        raise ConnectionError("Failed to connect to Ollama.")

    monkeypatch.setattr(services, "evaluation_query_candidates", raise_ollama)
    with pytest.raises(HTTPException) as exc:
        routes.evaluation_query_candidates("eval_001")
    assert exc.value.status_code == 503
    assert "Ollama" in str(exc.value.detail)
    assert "BM25" in str(exc.value.detail)
