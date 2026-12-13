import pytest

from finsight.evaluation.metrics import (
    aggregate_metrics,
    ndcg_at_k,
    recall_at_k,
    reciprocal_rank,
)


def test_recall_at_k_uses_unique_relevant_evidence():
    qrels = {"a": 2, "b": 1, "c": 0}
    assert recall_at_k(["a", "a", "x"], qrels, 3) == pytest.approx(0.5)


def test_reciprocal_rank_uses_first_relevant_result():
    assert reciprocal_rank(["x", "b", "a"], {"a": 1, "b": 2}) == pytest.approx(0.5)


def test_ndcg_at_k_uses_graded_relevance_and_ideal_order():
    assert ndcg_at_k(["a", "b"], {"a": 1, "b": 3}, 2) == pytest.approx(
        (1 + 7 / 1.584962500721156) / (7 + 1 / 1.584962500721156)
    )


def test_no_judgments_return_none_and_are_excluded_from_aggregate():
    assert recall_at_k(["a"], {}, 5) is None
    assert reciprocal_rank(["a"], {}) is None
    assert ndcg_at_k(["a"], {}, 10) is None
    assert aggregate_metrics([{"recall@5": 0.5}, {"recall@5": None}]) == {
        "recall@5": 0.5,
        "recall@10": None,
        "mrr": None,
        "ndcg@10": None,
        "eligible_queries": 1,
        "unjudged_queries": 1,
    }
