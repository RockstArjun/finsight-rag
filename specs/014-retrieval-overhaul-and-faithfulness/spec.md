# Feature Specification: AI Retrieval Overhaul, Faithfulness Evaluation & Tenant-Scoped Cache

**Feature Branch**: `feat/014-retrieval-overhaul-and-faithfulness`
**Created**: 2026-12-22
**Status**: Implementing

## User Scenarios & Testing

### User Story 1 — Fix Section Metadata Mismatches & Tune Hybrid Retrieval (Priority: P1)
As a financial analyst or learner using Retrieval Lab and Evaluation benchmarks, I want queries specifying SEC section names (such as `Item 7 - Management's Discussion and Analysis`) to match corpus chunks regardless of curly vs. straight apostrophes or 70-character truncated headings, and I want weighted Reciprocal Rank Fusion (`RRF`) with financial synonym expansion so `hybrid` retrieval retains strong semantic table recall alongside keyword matches.

**Acceptance Scenarios**:
1. **Given** a chunk in Qdrant or BM25 carrying `"section": "Item 7 - Management\u2019s Discussion and Analysis of Financial Condition "` and a query filter `{"section": "Item 7 - Management's Discussion and Analysis"}`, **When** retrieval runs in `sparse` or `dense` mode, **Then** canonical section normalization (`normalize_section_key`, `extract_sec_item_code`, `section_matches`) matches the chunk cleanly instead of returning zero results.
2. **Given** `HybridRetriever` configured with weighted RRF (`dense_weight`, `sparse_weight`, `rrf_k`) and optional `expand_sparse_synonyms=True`, **When** a query mentions `"MSFT revenue"` or `"R&D"`, **Then** BM25 receives domain synonyms (`net sales total revenue`, `research and development`) while dense search embeds the unmodified original query.

### User Story 2 — Sub-10ms Fast Table-Aware Reranker & Markdown Table Normalization (Priority: P1)
As an engineer running live search and 4-mode evaluations on CPU, I want a fast deterministic table-aware reranker option (`fast_table_aware`) alongside Markdown table-to-prose normalization so financial tables (`| Total gross margin percentage | 46.2 | % |`) rank accurately at the top in milliseconds rather than timing out at ~58 seconds.

**Acceptance Scenarios**:
1. **Given** candidates containing raw Markdown financial tables and narrative prose, **When** `Reranker(backend="fast_table_aware", max_candidates=16).rerank(...)` executes, **Then** `normalize_table_for_rerank()` strips separator pipes into clean rows, numeric table evidence receives an appropriate numeric/table-intent boost, and scoring finishes in milliseconds with `reranker_model="fast-table-aware-v1"`.
2. **Given** bare `Reranker()` constructed with default arguments, **When** unit tests inspect its defaults, **Then** `backend="cross_encoder"` and `CrossEncoder("BAAI/bge-reranker-v2-m3", device="cpu", max_length=512)` behavior remain backward compatible.

### User Story 3 — Deterministic Claim & Numeric Faithfulness Evaluator + CI Regression Gate (Priority: P1)
As an AI engineer or learner in the Evaluation Lab, I want deterministic post-generation verification that not only checks whether `[ID ...]` markers exist in retrieved chunks, but parses every sentence and compares financial dollar/percentage magnitudes against cited evidence—paired with an automated offline CI regression gate (`scripts/eval_gate.py`).

**Acceptance Scenarios**:
1. **Given** an answer stating `"Apple FY2024 net sales were $391.0B [ID c1]."` backed by evidence reading `"| Total net sales | 391,035 | (in millions) |"`, **When** `evaluate_faithfulness()` runs, **Then** scale normalization aligns `$391.0B` with `391,035 million`, scoring `faithfulness_score = 1.0` and `numeric_accuracy = 1.0`.
2. **Given** an answer stating `"Apple FY2024 R&D was $34.1B [ID c2]."` against evidence reporting `31,370` (`in millions`), **When** `evaluate_faithfulness()` runs, **Then** the claim is flagged as `numeric_mismatch`, `$34.1B` appears in `hallucinated_numbers`, and `numeric_accuracy` drops below `1.0`.
3. **Given** `POST /api/v1/evaluation/faithfulness` or the React **Faithfulness & Numeric Fact-Check Sandbox** in `/evaluation`, **When** a learner selects presets or edits numbers live, **Then** per-claim statuses (`supported`, `numeric_mismatch`, `invalid_citation`, `uncited`) and score gauges update deterministically offline.

### User Story 4 — Tenant-Scoped Embedding & Search Cache (Priority: P2)
As a multi-tenant platform operator, I want repeated retrieval queries and identical query embeddings cached in Redis (with automatic LRU+TTL memory fallback when Redis is off) strictly scoped by `tenant_id`, `snapshot_id`, and a per-tenant invalidation epoch so repeat lookups drop below 2 ms with zero cross-tenant leakage.

**Acceptance Scenarios**:
1. **Given** `acme` executes a search and `northstar` immediately executes the identical query/filters/mode, **When** `RetrievalCache` serves both tenants, **Then** `northstar` never sees `acme`'s cached results, and uploading or deleting a private document for `acme` increments `acme`'s epoch so stale entries invalidate immediately.
2. **Given** repeat identical searches for the same tenant, **When** `POST /api/v1/retrieval/search` returns, **Then** `cache_hit` transitions from `false` to `true`, `GET /api/v1/retrieval/cache/stats` reflects live hit/miss counters, and `RetrievalPage` displays a `Cache HIT` badge.
