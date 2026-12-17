"""Retrieval-only evaluation orchestration shared by CLI and API."""

from __future__ import annotations

import json
import os
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from finsight.evaluation.metrics import aggregate_metrics, score_query
from finsight.retrieval.reranker import Reranker


def _default_reranker(top_k: int) -> Reranker:
    return Reranker(top_k=top_k)


def run_evaluation(
    rows: list[dict],
    retriever,
    index,
    collection: str,
    *,
    modes: list[str],
    candidate_k: int,
    output_path: str | Path | None = None,
    reranker_factory: Callable[[int], object] = _default_reranker,
    progress_callback: Callable[[int], None] | None = None,
) -> dict:
    """Evaluate retrieval modes against reviewed evidence qrels, never generation."""
    report = {
        "dataset": "data/evaluation/queries.jsonl",
        "dataset_version": "seed-v1",
        "snapshot_id": index.manifest.get("snapshot_id"),
        "collection": collection,
        "config": {"modes": modes, "candidate_k": candidate_k},
        "runs": [],
    }
    for mode in modes:
        per_query = []
        reranker = reranker_factory(10) if mode == "reranked" else None
        for row in rows:
            started = time.perf_counter()
            error = None
            results = []
            try:
                results = retriever.retrieve(
                    row["question"],
                    filters=row.get("filters") or {},
                    mode=mode,
                    candidate_k=candidate_k,
                    reranker=reranker,
                )
            except Exception as exc:  # noqa: BLE001 - persist query-scoped failure evidence.
                error = f"{type(exc).__name__}: {exc}"
            elapsed = (time.perf_counter() - started) * 1000
            qrels = (
                row.get("qrels") or {}
                if row.get("judgment_status") == "reviewed_evidence"
                else {}
            )
            per_query.append(
                {
                    "query_id": row.get("id"),
                    "question": row["question"],
                    "judgment_status": row.get("judgment_status", "unreviewed"),
                    "filters": row.get("filters") or {},
                    "candidate_ids": [result["chunk_id"] for result in results],
                    "results": results,
                    "latency_ms": round(elapsed, 2),
                    "error": error,
                    "metrics": score_query([result["chunk_id"] for result in results], qrels),
                }
            )
            if progress_callback:
                progress_callback(1)
        report["runs"].append(
            {
                "mode": mode,
                "metrics": aggregate_metrics([item["metrics"] for item in per_query]),
                "queries": per_query,
            }
        )
    if output_path is not None:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary_name = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as output:
                json.dump(report, output, indent=2, ensure_ascii=False)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary_name, target)
        except BaseException:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise
    return report


__all__ = ["run_evaluation"]
