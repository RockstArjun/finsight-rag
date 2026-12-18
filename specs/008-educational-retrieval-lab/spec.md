# Feature Specification: Educational Retrieval Lab, Open-Source Licensing & Spec-Driven Learning Path

**Feature Branch**: `codex/008-educational-retrieval-lab`

**Created**: 2026-12-18

**Status**: In Progress

**Input**: User description: "Open-source the platform with an educational non-commercial license and creator recognition (GitHub @RockstArjun, LinkedIn rockstarjun), teach the Spec Kit vibe-coding and from-scratch-to-production architecture, and make the Retrieval Lab self-explanatory in the UI so learners can inspect indexed documents and compare strategies with and without reranking."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Side-by-Side Retrieval Strategy Comparison with Rank Shifts (Priority: P1)

A learner opens Retrieval Lab, switches into **Compare A vs B** mode, selects two strategies (default: **Hybrid** without reranking vs **Reranked** with cross-encoder), and submits a query. Both strategies execute on the exact same query and filter set, displaying side-by-side ranked lists with chunk overlap counts, timing delta, and explicit rank-shift badges (`↑ +N`, `↓ -N`, `= SAME`, `★ NEW`, `DROPPED`) so the learner immediately sees how reranking or fusion changes evidence ordering and latency.

**Why this priority**: Directly comparing retrieval with vs without reranking (or semantic dense vs lexical BM25) is the primary interactive learning goal requested for Module 1.

**Independent Test**: Toggle Compare A vs B in Retrieval Lab, trigger a search, and verify two strategy requests execute in parallel with accurate overlap metrics and rank-shift badges rendered on each card.

**Acceptance Scenarios**:

1. **Given** Retrieval Lab is loaded, **When** the learner selects **Compare A vs B** (defaulting to Hybrid vs Reranked) and clicks Run comparison, **Then** both result columns display latency, result count, chunk overlap count, and per-chunk rank-shift badges comparing Strategy B against Strategy A.
2. **Given** Strategy B elevates a chunk from rank 5 in Strategy A to rank 1, **When** results render, **Then** Strategy B displays a positive lift indicator (`↑ +4`) and clearly indicates chunks that newly entered or dropped out of top-K.

---

### User Story 2 - Interactive Pipeline Stepper & Guided Lesson Presets (Priority: P2)

A newcomer unfamiliar with RAG wants to see *how* a query flows from raw text to ranked evidence without reading backend Python code first. In **Learn Mode** (on by default and toggleable globally), Retrieval Lab renders a 5-stage visual pipeline diagram (`Query & Filters` → `Dense Semantic / BM25 Lexical` → `RRF Fusion` → `Cross-Encoder Rerank` → `Context Expansion`) that highlights the stages active for the selected mode and displays a plain-English explainer, formula, and source-file link when clicked, alongside one-click **Guided Lesson** query presets proving specific retrieval tradeoffs.

**Why this priority**: Making the architecture visual and self-explanatory inside the live UI bridges the gap between conceptual diagrams and real code execution.

**Independent Test**: Click a Guided Lesson preset to populate query/mode/filters cleanly, click any pipeline stage to inspect its explanation and source link, and toggle global `Learn Mode` off/on in the top bar to confirm persistent educational chrome visibility.

**Acceptance Scenarios**:

1. **Given** `Learn Mode` is enabled, **When** the learner clicks a pipeline stage (`RRF Fusion`), **Then** an explanation panel appears describing what that stage computes and linking to the exact implementation file.
2. **Given** Guided Lesson presets are shown, **When** the learner clicks **"Reranker Lift (Hybrid vs Reranked)"**, **Then** the query, filters, and Compare A vs B strategies update automatically ready for execution.

---

### User Story 3 - Tenant-Safe Corpus & Chunk Inspector (Priority: P3)

Before running a search, a learner wants to see the actual documents, tickers, forms, and `prose` vs `table` chunks stored inside the corpus. Opening the collapsible **Browse Indexed Documents & Chunks** inspector loads corpus statistics and sample chunks, lets the learner filter by chunk type (`All` / `Prose` / `Table`) or ticker, and inspects truncated passage previews and metadata while strictly respecting organization boundaries.

**Why this priority**: Learners grasp embeddings and chunking dramatically faster once they inspect the concrete `prose` and `table` chunks produced by ingestion.

**Independent Test**: Expand the Corpus Inspector drawer, verify facet counts and chunk cards render from the corpus overview endpoint, switch between `Prose` and `Table` filters, and verify in backend tests that private chunks from Organization A are never visible to Organization B.

**Acceptance Scenarios**:

1. **Given** the learner expands the Corpus Inspector panel, **When** the overview loads, **Then** ticker counts, document form counts, `prose` vs `table` totals, and sample chunk previews render cleanly.
2. **Given** an organization has private uploaded documents, **When** an authenticated user from a different organization inspects the corpus overview, **Then** only shared public chunks and their own organization's private chunks appear.

---

### User Story 4 - Educational License, Author Recognition & Spec-Driven Learning Path (Priority: P4)

A visitor forks or clones the repository on GitHub to learn how FinSight was built from scratch to production using Spec Kit and AI-assisted engineering. Root files clearly establish non-commercial educational licensing, recognize **Arjun Chauhan** (`github.com/RockstArjun`, `linkedin.com/in/rockstarjun/`), and provide a structured folder-by-folder learning guide explaining both the production architecture and the Spec Kit vibe-coding workflow (`constitution → specify → plan → tasks → implement`).

**Why this priority**: Clear licensing, creator attribution, and a guided engineering walkthrough make the project safely shareable as an open-source educational showcase.

**Independent Test**: Inspect `LICENSE`, `NOTICE`, `README.md`, `docs/LEARNING_PATH.md`, `pyproject.toml`, `/openapi.json` license metadata, and the UI sidebar attribution links to confirm consistent educational licensing and creator attribution.

**Acceptance Scenarios**:

1. **Given** a developer inspects the repository root, **When** they open `LICENSE`, `NOTICE`, and `README.md`, **Then** they find the non-commercial educational license terms, clear attribution to Arjun Chauhan (`RockstArjun` / LinkedIn `rockstarjun`), and a direct walkthrough of the Spec Kit development workflow.
2. **Given** a learner opens the live Workbench UI or API Docs (`/openapi.json`), **When** they check API metadata or the navigation sidebar footer, **Then** both surface the creator attribution and educational license.

---

### Edge Cases

- What happens when Strategy A returns results and Strategy B returns 0 results (or fails due to provider/reranker unavailability)? Compare view displays Strategy A's passages and renders a graceful warning on Strategy B without crashing the workspace.
- What happens when the BM25 corpus snapshot is absent or uninitialized when opening the Corpus Inspector? The backend returns a safe `"unavailable"` empty overview payload (`total_chunks: 0`, empty lists) and never leaks host filesystem paths or tracebacks.
- What happens when `Learn Mode` is toggled off and the page reloads? The preference persists in browser storage while core Retrieval controls remain completely unaffected.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide a non-commercial educational open-source license (`LICENSE`) and attribution notice (`NOTICE`) granting free educational/non-commercial study, forking, and modification while reserving commercial rights, attributing **Arjun Chauhan** with GitHub (`https://github.com/RockstArjun`) and LinkedIn (`https://www.linkedin.com/in/rockstarjun/`).
- **FR-002**: Repository MUST include a structured learning guide (`docs/LEARNING_PATH.md`) documenting the from-scratch-to-production directory structure, recommended module study sequence, and the Spec Kit AI-assisted engineering workflow.
- **FR-003**: System MUST expose a read-only corpus inspection endpoint (`GET /api/v1/retrieval/corpus`) returning snapshot identity, facet distributions (`tickers`, `doc_types`, `chunk_types`), and filtered chunk previews (`ticker`, `doc_type`, `chunk_type`, `limit` 1..25) protected by `retrieval:read` permission and tenant visibility filtering.
- **FR-004**: Workbench UI MUST provide a persistent global **Learn Mode** toggle (`ON` by default) and reusable concept explanation banners linking each interactive workflow to its source files.
- **FR-005**: Retrieval Lab MUST support a **Compare A vs B** mode executing two chosen retrieval strategies in parallel on the same query/filters and rendering chunk overlap stats, timing comparison, and rank-shift badges (`↑`, `↓`, `=`, `NEW`, `DROPPED`).
- **FR-006**: Retrieval Lab MUST provide an interactive 5-stage visual pipeline diagram and curated **Guided Lesson** query presets that prefill query, filters, and strategy configuration in one click.
- **FR-007**: Retrieval Lab MUST provide a collapsible **Corpus & Chunk Inspector** showing real indexed tickers, document forms, and `prose` vs `table` chunk previews.

### Key Entities

- **CorpusFacetCount**: Aggregated label (`value`) and document chunk count (`count`) scoped to the caller's visible corpus slice.
- **CorpusChunkSample**: Safe preview representation of an indexed chunk (`chunk_id`, `text_preview`, `token_estimate`, `chunk_type`, `metadata`) with org visibility enforced.
- **CorpusOverviewResponse**: Snapshot status, total visible chunk count, faceted distributions, and filtered sample chunks.
- **RetrievalLessonPreset**: Named educational scenario linking a real financial question, recommended single/compare modes, filters, and learning takeaway.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Learners can compare any two retrieval strategies (e.g., Hybrid vs Reranked) side-by-side in one click and immediately inspect rank changes, newly surfaced chunks, and latency delta.
- **SC-002**: 100% of cross-tenant corpus overview requests exclude private chunks belonging to other organizations.
- **SC-003**: All automated checks pass after implementation: Python Ruff lint (`0` errors), Python unit & security tests with `>= 75%` branch coverage, and frontend Prettier, TypeScript, Oxlint (`0` errors, `0` warnings), Vitest coverage, and production build.
- **SC-004**: Educational licensing (`FinSight Educational & Non-Commercial Software License`), GitHub (`RockstArjun`), and LinkedIn (`rockstarjun`) attribution appear consistently across `LICENSE`, `NOTICE`, `pyproject.toml`, `README.md`, `docs/LEARNING_PATH.md`, OpenAPI metadata, and the React shell.

## Assumptions

- Applying the bespoke `FinSight Educational & Non-Commercial Software License` (`LICENSE`, with optional PolyForm Noncommercial 1.0.0 reference documented in `docs/LEARNING_PATH.md`) fulfills the request for an educational, non-commercial open-source license; the author remains the sole copyright holder able to grant commercial exceptions.
- Inspecting indexed sample chunks reads from the in-memory/snapshot `BM25Index` aligned 1:1 with Qdrant (`visibility_matches`), avoiding extra heavy Qdrant scroll queries on page load while keeping tenant isolation identical to search.
