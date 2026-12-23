"""Unit tests for deterministic claim/numeric faithfulness evaluation and CI gate."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from finsight.api.main import app
from finsight.evaluation.faithfulness import (
    detect_text_scale,
    evaluate_faithfulness,
    extract_numeric_mentions,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import eval_gate  # noqa: E402


def test_detect_text_scale_and_extract_numeric_mentions():
    text = (
        "FY2024 Consolidated Statements (in millions): Total net sales $ 391,035; "
        "gross margin percentage 46.2%; credit spread tightening 150 bps."
    )
    assert detect_text_scale(text) == 1e6
    mentions = extract_numeric_mentions(text, default_scale=1e6)
    raws = [item["raw"] for item in mentions]
    assert "$ 391,035" in raws
    assert "46.2%" in raws
    assert "150 bps" in raws
    # Fiscal year must not be treated as a currency quantity.
    assert all("2024" not in r for r in raws)


def test_faithfulness_evaluates_grounded_hallucinated_uncited_and_invalid_claims():
    evidence = [
        {
            "chunk_id": "aapl-sales",
            "text": "Consolidated Statements of Operations (in millions): Total net sales $ 391,035; Gross margin 46.2%.",
        },
        {
            "chunk_id": "aapl-rd",
            "text": "Operating expenses (in millions): Research and development $ 31,370.",
        },
    ]

    grounded = evaluate_faithfulness(
        "Apple reported FY2024 total net sales of $391.0B and 46.2% gross margin [ID aapl-sales]. "
        "Research and development spending totaled $31,370 million [ID aapl-rd].",
        evidence,
    )
    assert grounded["faithfulness_score"] == 1.0
    assert grounded["numeric_accuracy"] == 1.0
    assert grounded["numeric_mismatch_count"] == 0
    assert grounded["hallucinated_numbers"] == []
    assert grounded["supported_claim_count"] == 2

    numeric_hallucination = evaluate_faithfulness(
        "Apple's FY2024 R&D expense surged to $34.1B [ID aapl-rd].",
        evidence,
    )
    assert numeric_hallucination["faithfulness_score"] == 0.0
    assert numeric_hallucination["numeric_accuracy"] == 0.0
    assert numeric_hallucination["numeric_mismatch_count"] == 1
    assert numeric_hallucination["hallucinated_numbers"] == ["$34.1B"]
    assert numeric_hallucination["claims"][0]["status"] == "numeric_mismatch"

    mixed = evaluate_faithfulness(
        "Net sales were $391.0B [ID aapl-sales]. Operating cash flow was $125B without citations. "
        "Capex hit $9.4B [ID unknown-999].",
        evidence,
    )
    assert mixed["total_claim_count"] == 3
    assert mixed["supported_claim_count"] == 1
    assert mixed["invalid_citation_count"] == 1
    assert [c["status"] for c in mixed["claims"]] == ["supported", "uncited", "invalid_citation"]


def test_faithfulness_handles_abstention_cleanly():
    result = evaluate_faithfulness(
        "The supplied filings contain insufficient evidence to confirm FY2030 revenue.",
        [{"chunk_id": "c1", "text": "Total net sales $391,035"}],
    )
    assert result["abstention_detected"] is True
    assert result["faithfulness_score"] == 1.0
    assert result["numeric_accuracy"] == 1.0


def test_faithfulness_api_endpoint_and_eval_gate_script(tmp_path):
    with TestClient(app) as client:
        res = client.post(
            "/api/v1/evaluation/faithfulness",
            json={
                "answer": "Apple FY2024 net sales hit $391.0B [ID c1]. R&D jumped to $34.1B [ID c2].",
                "evidence": [
                    {"chunk_id": "c1", "text": "(in millions) Total net sales $ 391,035"},
                    {"chunk_id": "c2", "text": "(in millions) Research and development $ 31,370"},
                ],
            },
        )
    assert res.status_code == 200
    body = res.json()
    assert body["supported_claim_count"] == 1
    assert body["numeric_mismatch_count"] == 1
    assert body["hallucinated_numbers"] == ["$34.1B"]
    assert body["faithfulness_score"] == 0.5

    assert eval_gate.main([]) == 0

    report_file = tmp_path / "report.json"
    report_file.write_text(
        json.dumps(
            {
                "runs": [
                    {"mode": "dense", "metrics": {"recall@10": 0.45, "mrr": 0.50}},
                ]
            }
        ),
        encoding="utf-8",
    )
    assert eval_gate.main(["--report", str(report_file), "--min-recall10", "0.70"]) == 1
