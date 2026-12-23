# Tasks: Spec 014 — AI Retrieval Overhaul, Faithfulness Evaluation & Tenant-Scoped Cache

- [x] **T001** Verify clean `main` baseline and branch `feat/014-retrieval-overhaul-and-faithfulness` + Spec Kit artifacts.
- [x] **T002** Add canonical SEC section normalization (`normalize_section_key`, `extract_sec_item_code`, `section_matches`) in `src/finsight/retrieval/filters.py` and Qdrant post-filter fallback in `src/finsight/indexing/vectorstore.py`.
- [x] **T003** Implement `src/finsight/retrieval/query_expansion.py` and weighted RRF + sparse query expansion options in `src/finsight/retrieval/hybrid_retriever.py`.
- [x] **T004** Implement `normalize_table_for_rerank()`, `FastTableAwareScorer`, and `backend`/`max_candidates` options in `src/finsight/retrieval/reranker.py`.
- [x] **T005** Build deterministic claim & numeric faithfulness evaluator (`src/finsight/evaluation/faithfulness.py`) and offline CI gate (`scripts/eval_gate.py`).
- [x] **T006** Implement tenant-scoped Redis/memory `RetrievalCache` & `CachedEmbedder` in `src/finsight/retrieval/cache.py`.
- [x] **T007** Wire weighted RRF, fast reranker, cache, and faithfulness routes/telemetry into `src/finsight/api/services.py`, `schemas.py`, `routes.py`, and `.env.example`.
- [x] **T008** Add backend unit & security tests (`tests/unit/test_retrieval_overhaul.py`, `tests/unit/test_faithfulness.py`).
- [x] **T009** Implement frontend `faithfulnessSim.ts`, `FaithfulnessSandbox.tsx`, `EvaluationPage.tsx` integration, `RetrievalPage.tsx` `Cache HIT` badge, API client/types, and Vitest specs.
- [x] **T010** Synchronize Platform Handbook chapters & Project Map, `LEARNING_NOTEBOOK.md`, `CURRENT_STATE.md`, `README.md`, and run all mandatory quality gates + Docker rebuild.
