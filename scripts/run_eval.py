"""CLI: python scripts/run_eval.py — runs finsight.evaluation.ragas_eval against the golden set."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent))

from naive_rag_baseline import run_naive_rag
from hybrid_rag import run_hybrid_rag
from finsight.ingestion.pipeline import build_vectorstore


def load_eval_set(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    items = load_eval_set("data/golden_eval_set.jsonl")
    vector_store = build_vectorstore()

    print(f"Running {len(items)} eval questions through BOTH pipelines...\n")

    for item in items:
        naive = run_naive_rag(item["question"], k=5, vector_store=vector_store)
        hybrid = run_hybrid_rag(item["question"])

        print("=" * 70)
        print(f"[{item['id']}] {item['category']}")
        print(f"Q: {item['question']}")
        print(f"\nGround truth:\n  {item['ground_truth']}")

        print(f"\n--- NAIVE (Phase 2) ---")
        print(f"Sources: {[r['metadata'].get('ticker') for r in naive['retrieved_chunks']]}")
        print(f"Answer: {naive['answer'][:300]}")

        print(f"\n--- HYBRID + RERANKED (Phase 3) ---")
        print(f"Sources: {[r['metadata'].get('ticker') for r in hybrid['retrieved_chunks']]}")
        print(f"Answer: {hybrid['answer'][:300]}")
        print()


if __name__ == "__main__":
    main()
