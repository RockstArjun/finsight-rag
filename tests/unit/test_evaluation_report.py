"""Offline unit tests verifying evaluation report compaction and latency summaries."""

from __future__ import annotations

import json
from pathlib import Path

from finsight.api import services


def test_evaluation_report_compacts_results_and_computes_latencies(monkeypatch, tmp_path: Path):
    dataset_path = tmp_path / "queries.jsonl"
    dataset_path.write_text(
        json.dumps(
            {
                "id": "eval_001",
                "question": "What was Apple FY2024 net sales?",
                "judgment_status": "reviewed_evidence",
                "reviewed_judgments": {"c1": 3},
                "qrels": {"c1": 3},
            }
        )
        + "\n"
    )
    report_path = tmp_path / "latest.json"
    heavy_text = "Consolidated Statements of Operations " * 200
    report_payload = {
        "dataset_version": "seed-v1",
        "snapshot_id": "finsight_filings_module1_v2:demo123",
        "runs": [
            {
                "mode": "dense",
                "metrics": {
                    "eligible_queries": 1,
                    "unjudged_queries": 1,
                    "recall@5": 0.75,
                    "recall@10": 1.0,
                    "mrr": 1.0,
                    "ndcg@10": 0.85,
                },
                "queries": [
                    {
                        "query_id": "eval_001",
                        "question": "What was Apple FY2024 net sales?",
                        "judgment_status": "reviewed_evidence",
                        "filters": {"ticker": "AAPL"},
                        "candidate_ids": ["c1", "c2"],
                        "results": [
                            {"chunk_id": "c1", "text": heavy_text},
                            {"chunk_id": "c2", "text": heavy_text},
                        ],
                        "latency_ms": 100.0,
                        "error": None,
                        "metrics": {"recall@5": 0.75, "recall@10": 1.0, "mrr": 1.0, "ndcg@10": 0.85},
                    },
                    {
                        "query_id": "eval_002",
                        "question": "What is the unanswerable risk factor?",
                        "judgment_status": "reviewed_no_relevant",
                        "filters": {},
                        "candidate_ids": [],
                        "results": [],
                        "latency_ms": 300.0,
                        "error": "Timeout on test query",
                        "metrics": {},
                    },
                    {
                        "query_id": "eval_003",
                        "question": "How did gross margin trend?",
                        "judgment_status": "reviewed_evidence",
                        "filters": {"ticker": "MSFT"},
                        "result_count": 12,
                        "latency_ms": 200.0,
                        "error": None,
                        "metrics": {"recall@5": 0.5, "recall@10": 0.5, "mrr": 0.5, "ndcg@10": 0.4},
                    },
                ],
            }
        ],
    }
    report_path.write_text(json.dumps(report_payload))

    monkeypatch.setenv("EVAL_DATASET_PATH", str(dataset_path))
    monkeypatch.setenv("EVAL_REPORT_PATH", str(report_path))

    result = services.evaluation_report()
    assert result["status"] == "complete"
    assert result["snapshot_id"] == "finsight_filings_module1_v2:demo123"
    assert len(result["runs"]) == 1

    run = result["runs"][0]
    assert run["mode"] == "dense"
    assert run["median_latency_ms"] == 200.0
    assert run["p95_latency_ms"] == 300.0
    assert run["error_count"] == 1
    assert len(run["queries"]) == 3

    first_query = run["queries"][0]
    assert "results" not in first_query
    assert "candidate_ids" not in first_query
    assert first_query["result_count"] == 2
    assert first_query["metrics"]["mrr"] == 1.0
    assert run["queries"][2]["result_count"] == 12


def test_evaluation_report_returns_not_run_when_missing(monkeypatch, tmp_path: Path):
    dataset_path = tmp_path / "missing_queries.jsonl"
    report_path = tmp_path / "missing_latest.json"
    monkeypatch.setenv("EVAL_DATASET_PATH", str(dataset_path))
    monkeypatch.setenv("EVAL_REPORT_PATH", str(report_path))

    result = services.evaluation_report()
    assert result["status"] == "not_run"
    assert result["snapshot_id"] is None
    assert result["runs"] == []
    assert result["metrics"]["mrr"] is None
