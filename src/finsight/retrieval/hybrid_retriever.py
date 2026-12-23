"""Deterministic dense, sparse, hybrid, and reranked retrieval."""

from __future__ import annotations

import inspect
from collections.abc import Callable

from finsight.retrieval.entity_extraction import decompose_query, extract_query_entities
from finsight.retrieval.filters import build_filters, strip_reserved_filters, visibility_matches
from finsight.retrieval.query_expansion import expand_financial_query


def _accepts_kwarg(fn: Callable, kwarg: str) -> bool:
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return False
    return kwarg in sig.parameters or any(
        param.kind == inspect.Parameter.VAR_KEYWORD for param in sig.parameters.values()
    )


class HybridRetriever:
    def __init__(
        self,
        vector_store,
        bm25_index,
        top_k: int = 12,
        rrf_k: int = 60,
        *,
        dense_weight: float = 1.0,
        sparse_weight: float = 1.0,
        expand_sparse_synonyms: bool = False,
    ):
        if top_k < 1 or rrf_k < 1:
            raise ValueError("top_k and rrf_k must be positive")
        if dense_weight <= 0 or sparse_weight <= 0:
            raise ValueError("dense_weight and sparse_weight must be positive")
        self.vector_store = vector_store
        self.bm25_index = bm25_index
        self.top_k = top_k
        self.rrf_k = rrf_k
        self.dense_weight = float(dense_weight)
        self.sparse_weight = float(sparse_weight)
        self.expand_sparse_synonyms = bool(expand_sparse_synonyms)

    def retrieve(
        self,
        query: str,
        filters: dict | None = None,
        mode: str = "hybrid",
        candidate_k: int | None = None,
        reranker=None,
        context_expander: Callable[[list[dict]], list[dict]] | None = None,
        tenant_id: str | None = None,
    ) -> list[dict]:
        if not query or not query.strip():
            return []
        mode = {"bm25": "sparse", "hybrid_reranked": "reranked"}.get(mode, mode)
        if mode not in {"dense", "sparse", "hybrid", "reranked"}:
            raise ValueError(f"unsupported retrieval mode: {mode}")
        candidate_k = candidate_k or self.top_k
        if candidate_k < 1:
            raise ValueError("candidate_k must be positive")

        # Keep an explicit user filter authoritative while adding deterministic
        # entity/period constraints inferred from the query. Comparisons are
        # searched as separately scoped subqueries and merged by best rank.
        inferred = extract_query_entities(query)
        safe_filters = strip_reserved_filters(filters)
        effective_filters = build_filters({**inferred, **safe_filters})
        subqueries = decompose_query(query, effective_filters)
        if len(subqueries) > 1:
            merged: dict[str, dict] = {}
            ranked_subquery_ids: list[list[str]] = []
            for subquery in subqueries:
                part = self.retrieve(
                    subquery["query"],
                    filters=subquery["filters"],
                    mode=mode,
                    candidate_k=candidate_k,
                    reranker=reranker,
                    context_expander=None,
                    tenant_id=tenant_id,
                )
                ranked_ids = []
                for item in part:
                    chunk_id = str(item["chunk_id"])
                    ranked_ids.append(chunk_id)
                    previous = merged.get(chunk_id)
                    if previous is None or float(
                        item.get("fused_score", item.get("score", 0))
                    ) > float(previous.get("fused_score", previous.get("score", 0))):
                        merged[chunk_id] = {**item, "matched_filters": subquery["filters"]}
                ranked_subquery_ids.append(ranked_ids)

            # Comparisons need evidence for each scope. Interleave each
            # independently ranked result list so one issuer/period cannot
            # consume the entire top-k solely due to score scale differences.
            ordered_ids = []
            seen_ids = set()
            for rank in range(max(map(len, ranked_subquery_ids), default=0)):
                for ranked_ids in ranked_subquery_ids:
                    if rank >= len(ranked_ids):
                        continue
                    chunk_id = ranked_ids[rank]
                    if chunk_id not in seen_ids:
                        seen_ids.add(chunk_id)
                        ordered_ids.append(chunk_id)
                    if len(ordered_ids) >= self.top_k:
                        break
                if len(ordered_ids) >= self.top_k:
                    break
            results = [merged[chunk_id] for chunk_id in ordered_ids]
            return (
                context_expander(results) if context_expander is not None and results else results
            )
        filters = effective_filters

        dense_kwargs = (
            {"tenant_id": tenant_id}
            if _accepts_kwarg(self.vector_store.similarity_search, "tenant_id")
            else {}
        )
        sparse_kwargs = (
            {"tenant_id": tenant_id}
            if _accepts_kwarg(self.bm25_index.search, "tenant_id")
            else {}
        )

        sparse_query = expand_financial_query(query) if self.expand_sparse_synonyms else query
        if mode == "dense":
            results = self._annotate(
                self.vector_store.similarity_search(
                    query, k=candidate_k, filters=filters, **dense_kwargs
                ),
                "dense",
            )
        elif mode == "sparse":
            results = self._annotate(
                self.bm25_index.search(
                    sparse_query, k=candidate_k, filters=filters, **sparse_kwargs
                ),
                "sparse",
            )
        else:
            dense = self.vector_store.similarity_search(
                query, k=candidate_k, filters=filters, **dense_kwargs
            )
            sparse = self.bm25_index.search(
                sparse_query, k=candidate_k, filters=filters, **sparse_kwargs
            )
            results = self._reciprocal_rank_fusion([dense, sparse])
            if mode == "reranked":
                if reranker is None:
                    raise ValueError("reranker is required for reranked mode")
                results = reranker.rerank(query, results)

        # Defense in depth: guarantee private chunks never cross tenant boundaries.
        results = [
            item
            for item in results
            if visibility_matches(item.get("metadata") or {}, tenant_id)
        ]
        results = results[: self.top_k]
        if context_expander is not None and results:
            expander_kwargs = (
                {"tenant_id": tenant_id} if _accepts_kwarg(context_expander, "tenant_id") else {}
            )
            results = context_expander(results, **expander_kwargs)
        return results

    @staticmethod
    def _annotate(ranked: list[dict], source: str) -> list[dict]:
        return [
            {
                **dict(item),
                f"{source}_rank": rank,
                f"{source}_score": float(item.get("score", 0.0)),
            }
            for rank, item in enumerate(ranked, start=1)
        ]

    def _reciprocal_rank_fusion(self, ranked_lists: list[list[dict]]) -> list[dict]:
        scores: dict[str, float] = {}
        chunk_lookup: dict[str, dict] = {}
        component_ranks: dict[str, dict[str, int]] = {}

        for list_index, ranked_list in enumerate(ranked_lists):
            source = "dense" if list_index == 0 else "sparse"
            weight = self.dense_weight if list_index == 0 else self.sparse_weight
            for rank, item in enumerate(ranked_list, start=1):
                chunk_id = str(item["chunk_id"])
                scores[chunk_id] = scores.get(chunk_id, 0.0) + (weight / (self.rrf_k + rank))
                existing = chunk_lookup.setdefault(chunk_id, dict(item))
                existing[f"{source}_score"] = float(item.get("score", 0.0))
                component_ranks.setdefault(chunk_id, {})[f"{source}_rank"] = rank

        sorted_ids = sorted(scores, key=lambda chunk_id: (-scores[chunk_id], chunk_id))
        fused = []
        for chunk_id in sorted_ids:
            item = dict(chunk_lookup[chunk_id])
            item.update(component_ranks[chunk_id])
            item["fused_score"] = scores[chunk_id]
            fused.append(item)
        return fused
