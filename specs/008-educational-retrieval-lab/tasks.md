# Tasks: Educational Retrieval Lab, Licensing & Spec-Driven Learning Path

**Input**: Design documents from `/specs/008-educational-retrieval-lab/`  
**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [data-model.md](./data-model.md), [contracts/retrieval-corpus.md](./contracts/retrieval-corpus.md)

## Phase 1: Setup & Spec Governance

- [x] T001 Create feature branch `codex/008-educational-retrieval-lab` and `.specify/feature.json` pointing to `specs/008-educational-retrieval-lab`
- [x] T002 Create Spec Kit design artifacts in `specs/008-educational-retrieval-lab/` (`spec.md`, `checklists/requirements.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/retrieval-corpus.md`, `quickstart.md`, `tasks.md`)

## Phase 2: User Story 4 — Educational License, Attribution & Spec-Driven Learning Guide (Priority: P4)

- [x] T003 [P] [US4] Create FinSight Educational & Non-Commercial Software `LICENSE` with Arjun Chauhan copyright in `LICENSE`
- [x] T004 [P] [US4] Create formal creator attribution (`RockstArjun` GitHub + LinkedIn `rockstarjun`) in `NOTICE`
- [x] T005 [P] [US4] Add author, license, and LinkedIn/GitHub URLs to `pyproject.toml`
- [x] T006 [US4] Add `API_LICENSE`, creator contact details, and LinkedIn link in `src/finsight/api/openapi.py` and `src/finsight/api/main.py`
- [x] T007 [US4] Author from-scratch-to-production architecture and Spec Kit vibe-coding guide in `docs/LEARNING_PATH.md`
- [x] T008 [US4] Add Creator Recognition, Educational Non-Commercial license section, and `docs/LEARNING_PATH.md` link in `README.md`

## Phase 3: User Story 3 — Tenant-Safe Corpus & Chunk Inspector Backend (Priority: P3)

- [x] T009 [P] [US3] Add `CorpusFacetCount`, `CorpusChunkSample`, and `CorpusOverviewResponse` (see `data-model.md` `CorpusOverviewResponse.total_chunks`, `CorpusChunkSample.text_preview`) in `src/finsight/api/schemas.py`
- [x] T010 [US3] Implement tenant-isolated `retrieval_corpus_overview` using `visibility_matches` in `src/finsight/api/services.py`
- [x] T011 [US3] Expose `GET /api/v1/retrieval/corpus` protected by `_PERM_RETRIEVAL_READ` in `src/finsight/api/routes.py`
- [x] T012 [US3] Add unit & tenant-isolation tests for corpus overview endpoint in `tests/unit/test_corpus_explorer.py`

## Phase 4: User Stories 1, 2 & 3 — Learn Mode, Guided Lessons, Pipeline Diagram, Compare A vs B & Corpus Drawer (Priorities: P1–P3)

- [x] T013 [P] [US2] Create persistent `LearnModeProvider` context in `web/src/shared/learn/learnContext.tsx` and reusable banner in `web/src/shared/components/LearnBanner.tsx`
- [x] T014 [US2] Wire `LearnModeProvider`, topbar `Learn Mode` toggle, and sidebar creator attribution in `web/src/app/App.tsx` and `web/src/shared/components/AppShell.tsx`
- [x] T015 [P] [US3] Add `CorpusOverviewResponse` types and `getCorpusOverview` client call in `web/src/shared/api/types.ts` and `web/src/shared/api/client.ts`
- [x] T016 [P] [US2] Create 5 curated retrieval lessons in `web/src/features/retrieval/lessons.ts` and interactive 5-stage pipeline explainer in `web/src/features/retrieval/components/RetrievalPipelineDiagram.tsx`
- [x] T017 [P] [US1] Create side-by-side A vs B comparison view with overlap, timing delta, and rank-shift badges in `web/src/features/retrieval/components/CompareView.tsx`
- [x] T018 [P] [US3] Create collapsible Corpus & Chunk Inspector panel in `web/src/features/retrieval/components/CorpusExplorer.tsx`
- [x] T019 [US1] Integrate `Single` vs `Compare A vs B`, `LearnBanner`, Lessons, Pipeline Diagram, and Corpus Inspector into `web/src/features/retrieval/RetrievalPage.tsx` and style cleanly with Obsidian tokens in `web/src/styles.css`

## Phase 5: Polish, Lint Hygiene & Verification

- [x] T020 Fix pre-existing Oxlint warning in `web/src/features/admin/AdminPage.tsx`
- [x] T021 Expand unit tests in `web/src/features/retrieval/RetrievalPage.test.tsx`, `web/src/app/App.test.tsx`, and `tests/unit/test_openapi_docs.py`
- [x] T022 Run full backend Ruff, Pytest branch coverage (`>= 75%`), frontend Prettier/Vitest/tsc/oxlint/vite build, and rebuild live Docker stack (`npm run up:build`)
