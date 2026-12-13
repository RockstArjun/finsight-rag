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
