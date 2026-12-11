# Tasks: Deterministic Filing Chunks

**Input**: Design documents from `specs/001-deterministic-filing-chunks/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`

**Tests**: Required by the feature specification; tests are written before implementation.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

**Purpose**: Prepare isolated, offline test fixtures.

- [x] T001 Confirm pytest configuration and existing `RawDocument` construction in `pyproject.toml` and `src/finsight/ingestion/loaders.py`

## Phase 2: Foundational

**Purpose**: Define the deterministic identity contract used by prose and table chunks.

- [x] T002 Add a private versioned stable-ID helper in `src/finsight/ingestion/chunkers.py` that hashes selected source identity, type, position, settings, and text

## Phase 3: User Story 1 - Reproducible Filing Ingestion (Priority: P1)

**Goal**: Repeated input/configuration produces stable, source-specific chunk IDs.

**Independent Test**: `pytest -q tests/unit/test_chunkers.py`

### Tests

- [x] T003 [P] [US1] Add prose ID repeatability, content/source/setting sensitivity, duplicate-position, and metadata-copy tests in `tests/unit/test_chunkers.py`

### Implementation

- [x] T004 [US1] Replace random prose UUIDs with the versioned stable-ID helper in `src/finsight/ingestion/chunkers.py`

## Phase 4: User Story 2 - Section-Accurate Evidence (Priority: P1)

**Goal**: Prose chunks and overlap respect filing section boundaries.

**Independent Test**: Section boundary tests pass without external services.

### Tests

- [x] T005 [P] [US2] Add section split, section metadata, overlap isolation, oversized element, and empty input tests in `tests/unit/test_chunkers.py`

### Implementation

- [x] T006 [US2] Flush the active prose buffer on section changes and reset overlap across sections in `src/finsight/ingestion/chunkers.py`

## Phase 5: User Story 3 - Table Chunk Identity (Priority: P2)

**Goal**: Table chunks are stable and retain cleaned text and source metadata.

**Independent Test**: Repeated identical table fixture yields an identical ID.

### Tests

- [x] T007 [P] [US3] Add table ID repeatability, source sensitivity, cleanup, and metadata-copy tests in `tests/unit/test_chunkers.py`

### Implementation

- [x] T008 [US3] Replace random table UUIDs with stable IDs that include table position and cleaned content in `src/finsight/ingestion/chunkers.py`

## Phase 6: Polish

- [x] T009 Run `PYTHONPATH=src pytest -q tests/unit/test_chunkers.py` and `PYTHONPATH=src pytest -q tests/unit`; both passed (9 tests).
- [x] T010 Update `specs/001-deterministic-filing-chunks/quickstart.md` with the focused test invocation and prerequisites

## Dependencies & Execution Order

- T001 → T002 → user story tests and implementations.
- US1: T003 must fail before T004.
- US2: T005 must fail before T006.
- US3: T007 must fail before T008.
- Final verification depends on T004, T006, and T008.

## Implementation Strategy

Deliver the ID helper and prose behavior first, then section isolation, then tables. Keep each test-first change independently reviewable. Stop before any persisted index migration.
