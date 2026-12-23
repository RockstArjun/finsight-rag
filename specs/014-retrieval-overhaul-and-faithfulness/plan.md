# Implementation Plan: Spec 014 — AI Retrieval Overhaul, Faithfulness Evaluation & Tenant-Scoped Cache

## Architecture & Module Breakdown

1. **Canonical Section Normalization** (`src/finsight/retrieval/filters.py`, `src/finsight/indexing/vectorstore.py`)
   - Normalize curly/straight quotes, case, whitespace, truncated headings, and canonical `Item N[A-Z]` SEC prefixes across both BM25 in-memory metadata filtering and Qdrant post-filter fallback when exact payload matches return empty.
2. **Weighted RRF & Financial Query Expansion** (`src/finsight/retrieval/query_expansion.py`, `src/finsight/retrieval/hybrid_retriever.py`)
   - Deterministic financial glossary expansion (`expand_financial_query`) applied selectively to sparse BM25 queries when enabled, paired with configurable `dense_weight`, `sparse_weight`, and `rrf_k` in `_reciprocal_rank_fusion()`. Default `1.0`/`1.0`/`False` maintains 100% backward compatibility with unit tests.
3. **Fast Table-Aware Reranker** (`src/finsight/retrieval/reranker.py`)
   - `normalize_table_for_rerank()` converts Markdown pipe tables into clean prose key-value lines and drops delimiter noise.
   - `FastTableAwareScorer` provides sub-10ms deterministic CPU scoring boosting exact table/numeric passages for quantitative queries, selectable via `Reranker(backend="fast_table_aware", max_candidates=16)`. Default `backend="cross_encoder"` preserves exact lazy `CrossEncoder` semantics.
4. **Deterministic Claim & Numeric Faithfulness Evaluator + CI Gate** (`src/finsight/evaluation/faithfulness.py`, `scripts/eval_gate.py`)
   - Combines inline citation verification (`validate_citations`) with sentence-level numeric unit/scale alignment (`$391.0B` <-> `391,035` in millions, `%`, `bps`) and explicit abstention detection.
   - Exposed via `POST /api/v1/evaluation/faithfulness`, logged into OpenTelemetry agent/gateway traces, gated via `scripts/eval_gate.py`, and mirrored 1:1 offline in `web/src/features/evaluation/faithfulnessSim.ts`.
5. **Tenant-Scoped Retrieval & Embedding Cache** (`src/finsight/retrieval/cache.py`, `src/finsight/api/services.py`, `routes.py`)
   - Dual-tier Redis (optional when `REDIS_URL` is configured, fail-open) + bounded thread-safe LRU/TTL cache keyed by `(tenant_id, snapshot_id, tenant_epoch, ...)` with explicit invalidation hooks on private document ingestion/deletion.
   - Telemetry exposed via `GET /api/v1/retrieval/cache/stats` and `GET /api/v1/health` (`retrieval_cache`), plus `cache_hit` flag on `SearchResponse`.

## Constitution & AGENTS.md Compliance Check

- Single PostgreSQL database unchanged (`finsight`).
- Tenant isolation enforced across cache keys, Qdrant section fallback, and BM25 matching (`visibility_matches` defense-in-depth preserved).
- Zero external API keys or network calls needed for unit tests or interactive UI sandboxes.
- Zero `Module 1..6` or `Phase 1..N` user-facing labels.
