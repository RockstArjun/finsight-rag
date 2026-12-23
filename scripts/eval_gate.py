"""Offline CI regression gate for FinSight faithfulness and optional retrieval reports."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from finsight.evaluation.faithfulness import evaluate_faithfulness


def run_offline_faithfulness_checks(
    *, min_faithfulness: float = 0.99, min_numeric_accuracy: float = 0.99
) -> list[str]:
    failures: list[str] = []
    evidence = [
        {
            "chunk_id": "aapl-2024-sales",
            "text": "Consolidated Statements of Operations (in millions): Total net sales $ 391,035; Gross margin percentage 46.2%.",
        },
        {
            "chunk_id": "aapl-2024-rd",
            "text": "Operating expenses (in millions): Research and development $ 31,370.",
        },
    ]

    grounded = evaluate_faithfulness(
        "Apple reported FY2024 net sales of $391.0B with a 46.2% gross margin [ID aapl-2024-sales]. "
        "R&D expense was $31,370 million [ID aapl-2024-rd].",
        evidence,
    )
    if grounded["faithfulness_score"] < min_faithfulness:
        failures.append(
            f"grounded faithfulness {grounded['faithfulness_score']} < {min_faithfulness}"
        )
    if grounded["numeric_accuracy"] < min_numeric_accuracy:
        failures.append(
            f"grounded numeric_accuracy {grounded['numeric_accuracy']} < {min_numeric_accuracy}"
        )

    hallucinated = evaluate_faithfulness(
        "Apple's FY2024 R&D spending reached $34.1B [ID aapl-2024-rd].",
        evidence,
    )
    if hallucinated["numeric_mismatch_count"] < 1 or not hallucinated["hallucinated_numbers"]:
        failures.append("failed to catch silent numeric hallucination ($34.1B vs $31,370M)")

    fabricated_citation = evaluate_faithfulness(
        "Operating cash flow hit $118B [ID nonexistent-id].",
        evidence,
    )
    if fabricated_citation["invalid_citation_count"] < 1:
        failures.append("failed to catch invalid citation ID")

    abstention = evaluate_faithfulness(
        "The supplied filings contain insufficient evidence to answer FY2030 guidance.",
        evidence,
    )
    if not abstention["abstention_detected"] or abstention["faithfulness_score"] != 1.0:
        failures.append("failed to score explicit abstention as safe")

    return failures


def check_benchmark_report(
    report_path: Path,
    *,
    mode: str,
    min_recall10: float,
    min_mrr: float,
) -> list[str]:
    if not report_path.is_file():
        return [f"benchmark report not found: {report_path}"]
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    runs = payload.get("runs") or []
    selected = next((run for run in runs if run.get("mode") == mode), None)
    if selected is None:
        return [f"mode '{mode}' missing from benchmark report {report_path}"]
    metrics = selected.get("metrics") or {}
    failures: list[str] = []
    recall10 = metrics.get("recall@10")
    mrr = metrics.get("mrr")
    if recall10 is None or float(recall10) < min_recall10:
        failures.append(f"{mode} recall@10={recall10} < {min_recall10}")
    if mrr is None or float(mrr) < min_mrr:
        failures.append(f"{mode} mrr={mrr} < {min_mrr}")
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FinSight offline evaluation & faithfulness gate")
    parser.add_argument("--min-faithfulness", type=float, default=0.99)
    parser.add_argument("--min-numeric-accuracy", type=float, default=0.99)
    parser.add_argument("--report", type=Path, default=None)
    parser.add_argument("--mode", default="dense")
    parser.add_argument("--min-recall10", type=float, default=0.70)
    parser.add_argument("--min-mrr", type=float, default=0.70)
    args = parser.parse_args(argv)

    failures = run_offline_faithfulness_checks(
        min_faithfulness=args.min_faithfulness,
        min_numeric_accuracy=args.min_numeric_accuracy,
    )
    if args.report is not None:
        failures.extend(
            check_benchmark_report(
                args.report,
                mode=args.mode,
                min_recall10=args.min_recall10,
                min_mrr=args.min_mrr,
            )
        )

    if failures:
        for item in failures:
            print(f"[FAIL] {item}", file=sys.stderr)
        return 1

    print("[OK] Evaluation faithfulness regression gate passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
