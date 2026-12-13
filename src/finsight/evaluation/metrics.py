"""Deterministic retrieval metrics for graded evidence judgments."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from math import log2


def _relevant(qrels: Mapping[str, int]) -> dict[str, int]:
    return {str(evidence_id): int(grade) for evidence_id, grade in qrels.items() if int(grade) > 0}


def recall_at_k(ranked_ids: Iterable[str], qrels: Mapping[str, int], k: int) -> float | None:
    """Return the fraction of judged relevant evidence retrieved in the top k."""
    if k < 1:
        raise ValueError("k must be a positive integer")
    relevant = _relevant(qrels)
    if not relevant:
        return None
    found = set(list(ranked_ids)[:k]) & relevant.keys()
    return len(found) / len(relevant)


def reciprocal_rank(ranked_ids: Iterable[str], qrels: Mapping[str, int]) -> float | None:
    """Return reciprocal rank of the first item with positive relevance."""
    relevant = _relevant(qrels)
    if not relevant:
        return None
    for rank, evidence_id in enumerate(ranked_ids, start=1):
        if evidence_id in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(ranked_ids: Iterable[str], qrels: Mapping[str, int], k: int) -> float | None:
    """Calculate normalized discounted cumulative gain for relevance grades."""
    if k < 1:
        raise ValueError("k must be a positive integer")
    relevant = _relevant(qrels)
    if not relevant:
        return None

    def gain(grade: int, rank: int) -> float:
        return (2**grade - 1) / log2(rank + 1)

    dcg = sum(
        gain(relevant.get(evidence_id, 0), rank)
        for rank, evidence_id in enumerate(list(ranked_ids)[:k], start=1)
    )
    ideal_grades = sorted(relevant.values(), reverse=True)[:k]
    ideal = sum(gain(grade, rank) for rank, grade in enumerate(ideal_grades, start=1))
    return dcg / ideal if ideal else 0.0


def score_query(ranked_ids: Iterable[str], qrels: Mapping[str, int]) -> dict[str, float | None]:
    ranked = list(ranked_ids)
    return {
        "recall@5": recall_at_k(ranked, qrels, 5),
        "recall@10": recall_at_k(ranked, qrels, 10),
        "mrr": reciprocal_rank(ranked, qrels),
        "ndcg@10": ndcg_at_k(ranked, qrels, 10),
    }


def aggregate_metrics(rows: list[Mapping[str, float | None]]) -> dict[str, float | int | None]:
    """Macro-average judged rows and expose how many queries were excluded."""
    metric_names = ("recall@5", "recall@10", "mrr", "ndcg@10")
    eligible = [row for row in rows if any(row.get(name) is not None for name in metric_names)]
    report: dict[str, float | int | None] = {
        "eligible_queries": len(eligible),
        "unjudged_queries": len(rows) - len(eligible),
    }
    for name in metric_names:
        values = [float(row[name]) for row in eligible if row.get(name) is not None]
        report[name] = sum(values) / len(values) if values else None
    return report
