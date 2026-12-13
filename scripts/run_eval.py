"""Retrieval-only benchmark runner. It never invokes answer generation."""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from finsight.api.services import get_stack
from finsight.evaluation.dataset import load_dataset
from finsight.evaluation.metrics import aggregate_metrics, score_query
from finsight.retrieval.reranker import Reranker


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="data/evaluation/queries.jsonl")
    parser.add_argument("--output", default="data/evaluation/reports/latest.json")
    parser.add_argument("--modes", nargs="+", default=["dense", "sparse", "hybrid", "reranked"])
    parser.add_argument("--candidate-k", type=int, default=24)
    args = parser.parse_args()
    rows = load_dataset(args.dataset)
    retriever, index, collection = get_stack()
    report = {
        "dataset": str(args.dataset),
        "dataset_version": "seed-v1",
        "snapshot_id": index.manifest.get("snapshot_id"),
        "collection": collection,
        "config": {"modes": args.modes, "candidate_k": args.candidate_k},
        "runs": [],
    }
    for mode in args.modes:
        per_query = []
        # Load the cross-encoder once for this mode and reuse it across all
        # evaluation queries; model setup dominates short benchmark batches.
        reranker = Reranker(top_k=10) if mode == "reranked" else None
        for row in rows:
            started = time.perf_counter()
            error = None
            results = []
            try:
                results = retriever.retrieve(
                    row["question"],
                    filters=row.get("filters") or {},
                    mode=mode,
                    candidate_k=args.candidate_k,
                    reranker=reranker,
                )
            except Exception as exc:  # noqa: BLE001 - capture per-query failure into the benchmark report.
                error = f"{type(exc).__name__}: {exc}"
            elapsed = (time.perf_counter() - started) * 1000
            qrels = row.get("qrels") or {}
            per_query.append(
                {
                    "query_id": row.get("id"),
                    "question": row["question"],
                    "judgment_status": row.get("judgment_status", "unreviewed"),
                    "filters": row.get("filters") or {},
                    "candidate_ids": [r["chunk_id"] for r in results],
                    "results": results,
                    "latency_ms": round(elapsed, 2),
                    "error": error,
                    "metrics": score_query([r["chunk_id"] for r in results], qrels),
                }
            )
        report["runs"].append(
            {
                "mode": mode,
                "metrics": aggregate_metrics([x["metrics"] for x in per_query]),
                "queries": per_query,
            }
        )
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(
        json.dumps(
            {
                "output": str(target),
                "snapshot_id": report["snapshot_id"],
                "runs": len(report["runs"]),
                "judged_queries": sum(bool(row.get("qrels")) for row in rows),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
