"""Lazy runtime services; importing the API does not load embedding/reranker models."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from threading import Lock

_stack = None
_stack_lock = Lock()
_reranker_model = None
_reranker_lock = Lock()


def _build_stack():
    from finsight.indexing.bm25_index import BM25Index
    from finsight.ingestion.pipeline import build_vectorstore
    from finsight.retrieval.hybrid_retriever import HybridRetriever

    collection = os.getenv("QDRANT_COLLECTION", "finsight_filings")
    store = build_vectorstore()
    index = BM25Index()
    path = os.getenv("BM25_INDEX_PATH", "data/processed/bm25_index.json")
    if not Path(path).exists():
        from finsight.indexing.bm25_index import build_bm25_from_qdrant

        build_bm25_from_qdrant(os.getenv("QDRANT_URL", "http://localhost:6333"), collection, path)
    index.load(path)
    return HybridRetriever(store, index, top_k=50), index, collection


def get_stack():
    """Initialize the process-wide retrieval stack once under concurrent requests."""
    global _stack
    if _stack is None:
        with _stack_lock:
            if _stack is None:
                _stack = _build_stack()
    return _stack


def search(
    query: str, mode: str, top_k: int, candidate_k: int, filters: dict, expand_context: bool = False
) -> dict:
    retriever, index, _ = get_stack()
    started = time.perf_counter()
    reranker = get_reranker(top_k) if mode == "reranked" else None
    expander = retriever.vector_store.expand_parent_context if expand_context else None
    results = retriever.retrieve(
        query,
        filters=filters,
        mode=mode,
        candidate_k=candidate_k,
        reranker=reranker,
        context_expander=expander,
    )
    elapsed = (time.perf_counter() - started) * 1000
    return {
        "status": "ok" if results else "empty",
        "query": query,
        "mode": mode,
        "filters": filters,
        "results": results[:top_k],
        "timings_ms": {"retrieval": round(elapsed, 2)},
        "snapshot_id": index.manifest.get("snapshot_id"),
    }


def get_reranker(top_k: int):
    """Reuse the lazy cross-encoder without sharing mutable per-request settings."""
    global _reranker_model
    with _reranker_lock:
        from finsight.retrieval.reranker import Reranker

        if _reranker_model is None:
            _reranker_model = Reranker(
                device=os.getenv("RERANKER_DEVICE", "cpu")
            )._get_model()
        return Reranker(top_k=top_k, model=_reranker_model)


def health() -> dict:
    collection = os.getenv("QDRANT_COLLECTION", "finsight_filings")
    try:
        retriever, index, _ = get_stack()
        count = retriever.vector_store.count()
        return {
            "status": "ok",
            "qdrant": "connected",
            "collection": collection,
            "corpus_count": count,
            "bm25": "loaded",
            "snapshot_id": index.manifest.get("snapshot_id"),
        }
    except Exception as exc:  # noqa: BLE001 - report dependency failures as degraded health.
        return {
            "status": "degraded",
            "qdrant": f"unavailable: {type(exc).__name__}",
            "collection": collection,
            "corpus_count": None,
            "bm25": "unavailable",
            "snapshot_id": None,
        }


def evaluation_status() -> dict:
    from finsight.evaluation.dataset import load_dataset

    path = Path(os.getenv("EVAL_DATASET_PATH", "data/evaluation/queries.jsonl"))
    if not path.exists():
        path = Path("data/golden_eval_set.jsonl")
    rows = load_dataset(path) if path.exists() else []
    judged = [row for row in rows if row.get("qrels")]
    count = sum(len(row["qrels"]) for row in judged)
    return {
        "dataset_version": "seed-v1",
        "query_count": len(rows),
        "judged_query_count": len(judged),
        "evidence_judgment_count": count,
        "quality_metrics_available": bool(judged),
        "message": "Evidence metrics are unavailable until relevance judgments are reviewed."
        if not judged
        else "Evidence judgments are available.",
    }


def evaluation_report() -> dict:
    status = evaluation_status()
    report_path = Path(os.getenv("EVAL_REPORT_PATH", "data/evaluation/reports/latest.json"))
    if report_path.exists():
        saved = json.loads(report_path.read_text())
        return {
            "status": "complete",
            "dataset_version": saved.get("dataset_version", status["dataset_version"]),
            "coverage": {
                "queries": status["query_count"],
                "judged_queries": status["judged_query_count"],
                "evidence_judgments": status["evidence_judgment_count"],
            },
            "metrics": (saved.get("runs") or [{}])[0].get("metrics", {}),
            "caveats": ["Only evidence-judged queries contribute to relevance metrics."],
            "runs": saved.get("runs", []),
        }
    return {
        "status": "not_run",
        "dataset_version": status["dataset_version"],
        "coverage": {
            "queries": status["query_count"],
            "judged_queries": status["judged_query_count"],
            "evidence_judgments": status["evidence_judgment_count"],
        },
        "metrics": {"recall@5": None, "recall@10": None, "mrr": None, "ndcg@10": None},
        "caveats": [
            status["message"],
            "Legacy expected-source labels are diagnostic only, not evidence-level qrels.",
        ],
        "runs": [],
    }
