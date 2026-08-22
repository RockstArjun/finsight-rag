"""CLI: python scripts/run_eval.py — runs finsight.evaluation.ragas_eval against the golden set."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent))

from naive_rag_baseline import run_naive_rag
from finsight.ingestion.pipeline import build_vectorstore


def load_eval_set(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    items = load_eval_set("data/golden_eval_set.jsonl")
    vector_store = build_vectorstore()

    print(f"Running {len(items)} eval questions...\n")

    for item in items:
        result = run_naive_rag(item["question"], k=5, vector_store=vector_store)

        print("=" * 70)
        print(f"[{item['id']}] {item['category']}")
        print(f"Q: {item['question']}")
        print(f"\nGround truth:\n  {item['ground_truth']}")
        print(f"\nRetrieved sources:")
        for r in result["retrieved_chunks"]:
            m = r["metadata"]
            print(f"  - {m.get('ticker')} {m.get('doc_type')} {m.get('filing_date')} (score={r['score']:.3f})")
        print(f"\nActual answer:\n  {result['answer']}")
        print()


if __name__ == "__main__":
    main()
