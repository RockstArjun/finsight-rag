import json

import pytest

from finsight.evaluation.dataset import load_dataset


def test_loads_empty_qrels_as_unjudged(tmp_path):
    path = tmp_path / "queries.jsonl"
    path.write_text(json.dumps({"id": "q1", "question": "Find revenue", "qrels": {}}) + "\n")
    rows = load_dataset(path)
    assert rows[0]["qrels"] == {}


def test_rejects_invalid_qrels(tmp_path):
    path = tmp_path / "queries.jsonl"
    path.write_text(json.dumps({"question": "Find revenue", "qrels": {"chunk": -1}}))
    with pytest.raises(ValueError, match="qrels"):
        load_dataset(path)
