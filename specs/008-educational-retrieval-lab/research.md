# Research & Design Decisions: Spec Kit 008

## 1. Educational Open-Source License Choice
- **Decision**: Adopt the **FinSight Educational & Non-Commercial Software License** (`LICENSE`) paired with a formal **NOTICE** file (and document [PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0) in `docs/LEARNING_PATH.md` as an optional standardized alternative).
- **Rationale**: Standard permissive licenses (MIT, Apache 2.0) allow anyone to commercialize or resell the platform. The FinSight Educational & Non-Commercial Software License explicitly grants unrestricted educational study, personal learning, academic teaching, and non-commercial experimentation while reserving commercial, SaaS, and resale rights to the author (**Arjun Chauhan**).
- **Alternatives Considered**: CC BY-NC-SA 4.0 (discouraged by FSF/OSI for software); custom hand-written copyright text (ambiguous enforceability).

## 2. Corpus Inspection Data Source (`GET /api/v1/retrieval/corpus`)
- **Decision**: Compute facets (`tickers`, `doc_types`, `chunk_types`) and sample previews from the in-memory aligned `BM25Index` using `visibility_matches(metadata, org_id)`.
- **Rationale**: `BM25Index` already holds the exact `chunk_ids`, `chunk_texts`, and `chunk_metadata` aligned 1:1 with Qdrant (`finsight_filings_module1_v2`), enforces identical tenant visibility semantics (`org_id` isolation), and executes in sub-millisecond memory latency without hitting Qdrant scroll endpoints or requiring network I/O in offline tests.
- **Alternatives Considered**: Qdrant `scroll()` API on every drawer expand (slower, couples explorer availability to live vector socket during offline UI dev).

## 3. Side-by-Side Comparison Architecture (`Compare A vs B`)
- **Decision**: Run `search(query, strategyA, ...)` and `search(query, strategyB, ...)` concurrently in the browser (`Promise.allSettled`) rather than adding a compound backend compare endpoint.
- **Rationale**: Preserves clean REST contract semantics, attributes each request's true server timing & observability trace independently, keeps existing quota accounting intact, and degrades gracefully if Strategy B (e.g., cross-encoder rerank or unconfigured mode) fails or times out while Strategy A succeeds.
