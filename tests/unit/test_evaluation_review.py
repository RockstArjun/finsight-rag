import json

import pytest

from finsight.evaluation.review import EvaluationReviewStore


def make_store(tmp_path):
    path = tmp_path / "queries.jsonl"
    path.write_text(
        json.dumps(
            {
                "id": "q1",
                "question": "Find a directly supporting passage",
                "qrels": {},
                "judgment_status": "unreviewed_source_level_seed",
            }
        )
        + "\n"
    )
    return path, EvaluationReviewStore(path)


def test_partial_reviews_are_saved_as_drafts_and_excluded_from_qrels(tmp_path):
    path, store = make_store(tmp_path)
    result = store.save_judgments(
        "q1", {"evidence-1": 3}, complete=False, valid_evidence_ids={"evidence-1"}
    )

    row = json.loads(path.read_text())
    assert result["judgment_status"] == "in_progress"
    assert row["draft_qrels"] == {"evidence-1": 3}
    assert row["qrels"] == {}
    assert store.list_queries()[0]["draft_qrel_count"] == 1


def test_complete_review_promotes_only_explicit_human_labels(tmp_path):
    path, store = make_store(tmp_path)
    result = store.save_judgments(
        "q1",
        {"evidence-1": 3, "evidence-2": 1},
        complete=True,
        notes="Direct evidence and context.",
        valid_evidence_ids={"evidence-1", "evidence-2"},
    )

    row = json.loads(path.read_text())
    assert result["judgment_status"] == "reviewed_evidence"
    assert row["qrels"] == {"evidence-1": 3, "evidence-2": 1}
    assert row["annotation_notes"] == "Direct evidence and context."


@pytest.mark.parametrize(
    "grades,valid_ids,message",
    [
        ({"e1": 4}, {"e1"}, "grades must be 0, 1, 2, or 3"),
        ({"not-in-corpus": 2}, {"e1"}, "active corpus"),
    ],
)
def test_rejects_invalid_or_unknown_evidence_grades(tmp_path, grades, valid_ids, message):
    _, store = make_store(tmp_path)
    with pytest.raises(ValueError, match=message):
        store.save_judgments("q1", grades, complete=False, valid_evidence_ids=valid_ids)


def test_unknown_query_is_rejected_and_completed_negative_reviews_are_saved(tmp_path):
    path, store = make_store(tmp_path)
    with pytest.raises(KeyError):
        store.save_judgments("missing", {}, complete=False)
    result = store.save_judgments("q1", {"e1": 0}, complete=True)
    assert result["judgment_status"] == "reviewed_no_relevant"
    row = json.loads(path.read_text())
    assert row["reviewed_judgments"] == {"e1": 0}
    assert row["qrels"] == {}


def test_repeated_review_updates_one_jsonl_row_without_corrupting_file(tmp_path):
    path, store = make_store(tmp_path)
    store.save_judgments("q1", {"e1": 1}, complete=False)
    store.save_judgments("q1", {"e1": 2}, complete=True)
    rows = path.read_text().splitlines()
    assert len(rows) == 1
    assert json.loads(rows[0])["qrels"] == {"e1": 2}
