# Tasks: Retrieval Lab and Evidence Dashboard

**Input**: Design documents from `specs/002-advanced-retrieval-workbench/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`

**Tests**: Required by FR-010; write deterministic tests before implementation.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [x] T001 Add `.DS_Store`, `node_modules`, web build output, and local environment artifacts to `.gitignore` without changing existing user data
- [x] T002 Scaffold `web/` from the Vite React TypeScript template; add Vitest and React Testing Library scripts
- [x] T003 [P] Add FastAPI test/client and runtime dependencies to the project dev configuration without constructing models at import time

## Phase 2: Foundational Contracts

- [x] T004 Define shared metadata/filter and versioned corpus manifest types in `src/finsight/indexing/` and `src/finsight/retrieval/`
- [x] T005 [P] Define Pydantic API request/response schemas for search, health, evaluation status, and reports in `src/finsight/api/schemas.py`
- [x] T006 [P] Define TypeScript API/result/report types and typed fetch client in `web/src/types.ts` and `web/src/api/client.ts`

## Phase 3: User Story 4 - Safe Index Refresh and Consistent Corpora (Priority: P1)

**Goal**: Derive rich filing metadata and safely create an aligned, versioned dense/sparse corpus.

**Independent Test**: Offline fake-store ingestion/manifest tests verify metadata extraction, unique IDs, fingerprints, and old-source retention on failure.

### Tests

- [x] T007 [P] [US4] Add loader tests for DEI CIK/fiscal year/period/report date/amendment, Item headings, and malformed/missing tags in `tests/unit/test_loaders.py`
- [x] T008 [P] [US4] Add staged replacement failure/success and empty-input tests in `tests/unit/test_pipeline.py`
- [x] T009 [P] [US4] Add JSON BM25 roundtrip, manifest validation, duplicate-ID, empty corpus, and fingerprint tests in `tests/unit/test_bm25_index.py`
- [x] T010 [P] [US4] Add structured table serialization and fallback warning tests in `tests/unit/test_chunkers.py`

### Implementation

- [x] T011 [US4] Extract SEC Inline XBRL DEI metadata and recognize Item headings from heading-like filing elements in `src/finsight/ingestion/loaders.py`
- [x] T012 [US4] Serialize table HTML with row/column labels and warning-bearing text fallback in `src/finsight/ingestion/chunkers.py`
- [x] T013 [US4] Include CIK/accession/checksum/parser/chunker identity fields in deterministic chunk metadata/IDs in `src/finsight/ingestion/chunkers.py`
- [x] T014 [US4] Implement staged source replacement and delete only stale IDs after successful upsert in `src/finsight/ingestion/pipeline.py` and `src/finsight/indexing/vectorstore.py`
- [x] T015 [US4] Replace new BM25 snapshot persistence with safe JSON plus schema/config/ID manifest; reject or explicitly migrate legacy pickle artifacts in `src/finsight/indexing/bm25_index.py`
- [x] T016 [US4] Add corpus snapshot build/validation command with duplicate, required metadata, and dense/sparse alignment checks in `scripts/validate_corpus.py` and `scripts/build_bm25.py`

## Phase 4: User Story 1 - Traceable Retrieval Modes (Priority: P1)

**Goal**: Support consistent filters, dense/BM25/hybrid/reranked modes, comparison decomposition, and optional context expansion.

**Independent Test**: Fake vector/BM25/reranker tests verify each mode, shared filters, RRF ranks/ties, multi-entity/period constraints, and explicit failure behavior.

### Tests

- [x] T017 [P] [US1] Add filter normalization and Qdrant translation tests for scalar/list/range values in `tests/unit/test_filters.py`
- [x] T018 [P] [US1] Add entity/period extraction, ambiguity, and unsupported-entity tests in `tests/unit/test_entity_extraction.py`
- [x] T019 [P] [US1] Add dense/sparse/hybrid mode, duplicate IDs, component rank, ties, candidate depth, and context expansion tests in `tests/unit/test_retrieval.py`
- [x] T020 [P] [US1] Add lazy reranker ordering, empty list, and model failure tests in `tests/unit/test_reranker.py`

### Implementation

- [x] T021 [US1] Implement shared normalized filter contract for fiscal period/date/entity/form/section constraints in `src/finsight/retrieval/filters.py` and `src/finsight/indexing/vectorstore.py`
- [x] T022 [US1] Expand deterministic company/ticker, form, fiscal year, and quarter parsing with explicit ambiguity results in `src/finsight/retrieval/entity_extraction.py`
- [x] T023 [US1] Implement candidate-depth-aware RRF with deterministic tie ordering and component rank/score provenance in `src/finsight/retrieval/hybrid_retriever.py`
- [x] T024 [US1] Make reranker lazy/configurable, report model identity, and preserve non-reranked availability in `src/finsight/retrieval/reranker.py`
- [x] T025 [US1] Add deterministic query decomposition for multi-ticker/multi-period comparisons and deduplicated result merging in `src/finsight/retrieval/`
- [x] T026 [US1] Add optional adjacent/parent context expansion that retains child evidence IDs and metadata in `src/finsight/retrieval/`

## Phase 5: User Story 2 - Reproducible Retrieval Evaluation (Priority: P1)

**Goal**: Score retrieval from judged evidence qrels without invoking answer generation.

**Independent Test**: Hand-calculated fixtures match Recall@5/10, MRR, NDCG@10; unjudged records stay out of quality denominators.

### Tests

- [x] T027 [P] [US2] Add metric edge/graded relevance tests in `tests/unit/test_metrics.py`
- [x] T028 [P] [US2] Add dataset schema and invalid-qrel tests in `tests/unit/test_evaluation_dataset.py`
- [x] T029 [US2] Add deterministic evaluator mode orchestration/timing tests in `tests/unit/test_evaluation.py`

### Implementation

- [x] T030 [US2] Implement Recall@k, MRR, NDCG@k and per-query/macro aggregation in `src/finsight/evaluation/metrics.py`
- [x] T031 [US2] Implement JSONL dataset/qrel loading and validation, preserving legacy source-level seed judgment status in `src/finsight/evaluation/dataset.py`
- [x] T032 [US2] Implement retrieval-only run serialization, errors, timings, snapshot identity, and coverage in `scripts/run_eval.py`
- [x] T033 [US2] Add CLI modes/config selection and output paths; remove generator invocation from retrieval benchmarking in `scripts/run_eval.py`
- [x] T034 [US2] Add versioned evaluation query/qrel seed files and clearly mark unreviewed/source-level items in `data/evaluation/`

## Phase 6: User Story 3 - Web Retrieval Workbench (Priority: P1)

**Goal**: Let reviewers query, inspect evidence, and view honest benchmark status from React.

**Independent Test**: Vitest/RTL covers initial, loading, result, empty, error, and responsive navigation states with mocked API responses.

### Tests

- [x] T035 [P] [US3] Add frontend API client and main query-flow component tests in `web/src/**/*.test.tsx`
- [x] T036 [P] [US3] Add retrieval mode/filter/evidence/metric state tests in `web/src/**/*.test.tsx`

### Implementation

- [x] T037 [US3] Implement lazy health/search/evaluation service functions and structured errors in `src/finsight/api/services.py`
- [x] T038 [US3] Implement `/api/v1/health`, `/retrieval/search`, `/evaluation/status`, and `/evaluation/report` routes in `src/finsight/api/routes.py` and `main.py`
- [x] T039 [US3] Build responsive retrieval lab shell, navigation, service badges, and responsive styles in `web/src/App.tsx` and `web/src/styles.css`
- [x] T040 [US3] Build query controls for mode, top-k, ticker/form/fiscal period/section filters, presets, and submit state in `web/src/components/`
- [x] T041 [US3] Build ranked evidence cards with provenance, component ranks, scores, excerpts, and expansion in `web/src/components/`
- [x] T042 [US3] Build evaluation coverage/metrics view with dataset/snapshot identity and limitation notices in `web/src/components/`
- [x] T043 [US3] Configure Vite API proxy, production build settings, FastAPI CORS, and run instructions in `web/vite.config.ts`, `src/finsight/api/main.py`, and README

## Phase 7: Integration and Polish

- [x] T044 [P] Add service-gated retrieval integration tests with explicit Qdrant/Ollama prerequisites in `tests/integration/test_retrieval.py`
- [x] T045 Add exact CLI/API/UI workflows and environment configuration to `specs/002-advanced-retrieval-workbench/quickstart.md` and README
- [x] T046 Run Python unit tests, frontend tests, changed-scope Ruff, TypeScript checks, and Vite production build; record outcomes
- [x] T047 Refresh Module 1 current-state/acceptance report and distinguish implemented, measured, and unjudged behavior in `docs/modules/MODULE_1_ADVANCED_RETRIEVAL.md`
- [x] T048 Add thread/process race tests for same-source ingestion, API stack initialization, and atomic BM25 snapshot writes
- [x] T049 Bound embedding requests, split oversized prose/table chunks safely, and cover rollback/fallback behavior with regression tests
- [x] T050 Interleave comparison subquery results so multi-issuer/period retrieval preserves evidence from each scope

## Phase 8: End-to-end acceptance completion

- [x] T051 [US4] Select the validated Module 1 v2 Qdrant collection and matching BM25 snapshot as the Docker default, with an explicit override for other local snapshots.
- [x] T052 [US2] Add validated APIs for listing evaluation queries, retrieving review candidates, and atomically saving human-graded evidence qrels.
- [x] T053 [US2] Add a single-flight evaluation job API with progress, bounded execution, snapshot identity, and persisted reports.
- [x] T054 [US3] Build an evaluation review/run experience in the React workbench with candidate evidence, relevance grades, saved review state, run progress, report metrics, and failure states.
- [x] T055 [US2/US3] Add service-faked API tests and frontend tests for judgment persistence, concurrent run rejection, and review/run UI states.
- [x] T056 [FR-010] Add repeatable Python and TypeScript coverage commands with documented thresholds for the supported Module 1 and Module 2 code paths.

## Dependencies & Execution Order

- T001-T006 are foundational. T007-T010 tests precede T011-T016 source/index changes.
- Retrieval tests T017-T020 precede T021-T026. Evaluation T027-T029 precedes T030-T034.
- API/UI type contract T005-T006 precedes T035-T043. Frontend views depend on API contracts and do not fabricate missing data.
- Integration and end-to-end verification follows all implementation phases.

## Implementation Strategy

Implement offline contracts and tests first. Deliver source metadata and safe/index consistency before hybrid ranking; deliver ranking before evaluation; expose stable APIs before the React views. Build a new named corpus snapshot only after the code and validator are ready. Never overwrite the current Qdrant collection or legacy BM25 artifact during verification. Finish with explicit benchmark coverage and limitations rather than a quality claim unsupported by evidence judgments.
