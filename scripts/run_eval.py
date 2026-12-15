"""Retrieval-only benchmark runner. It never invokes answer generation."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from finsight.api.services import get_stack
from finsight.evaluation.dataset import load_dataset
from finsight.evaluation.runner import run_evaluation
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
    report = run_evaluation(
        rows,
        retriever,
        index,
        collection,
        modes=args.modes,
        candidate_k=args.candidate_k,
        output_path=args.output,
        reranker_factory=lambda top_k: Reranker(top_k=top_k),
    )
    print(
        json.dumps(
            {
                "output": args.output,
                "snapshot_id": report["snapshot_id"],
                "runs": len(report["runs"]),
                "judged_queries": sum(
                    row.get("judgment_status") == "reviewed_evidence" and bool(row.get("qrels"))
                    for row in rows
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
