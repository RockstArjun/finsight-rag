# Feature Specification: [FEATURE NAME]

**Feature Branch**: `[###-feature-name]`

**Created**: 2026-12-12

**Status**: Implemented; acceptance pending corpus refresh and judged evaluation

**Input**: User description: "$ARGUMENTS"

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.

  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.
  Think of each story as a standalone slice of functionality that can be:
  - Developed independently
  - Tested independently
  - Deployed independently
  - Demonstrated to users independently
-->

### User Story 1 - [Brief Title] (Priority: P1)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently - e.g., "Can be fully tested by [specific action] and delivers [specific value]"]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]
2. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 2 - [Brief Title] (Priority: P2)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 3 - [Brief Title] (Priority: P3)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

[Add more user stories as needed, each with an assigned priority]

### Edge Cases

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- What happens when [boundary condition]?
- How does system handle [error scenario]?

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

- **FR-001**: System MUST [specific capability, e.g., "allow users to create accounts"]
- **FR-002**: System MUST [specific capability, e.g., "validate email addresses"]
- **FR-003**: Users MUST be able to [key interaction, e.g., "reset their password"]
- **FR-004**: System MUST [data requirement, e.g., "persist user preferences"]
- **FR-005**: System MUST [behavior, e.g., "log all security events"]

*Example of marking unclear requirements:*

- **FR-006**: System MUST authenticate users via [NEEDS CLARIFICATION: auth method not specified - email/password, SSO, OAuth?]
- **FR-007**: System MUST retain user data for [NEEDS CLARIFICATION: retention period not specified]

### Key Entities *(include if feature involves data)*

- **[Entity 1]**: [What it represents, key attributes without implementation]
- **[Entity 2]**: [What it represents, relationships to other entities]

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: [Measurable metric, e.g., "Users can complete account creation in under 2 minutes"]
- **SC-002**: [Measurable metric, e.g., "System handles 1000 concurrent users without degradation"]
- **SC-003**: [User satisfaction metric, e.g., "90% of users successfully complete primary task on first attempt"]
- **SC-004**: [Business metric, e.g., "Reduce support tickets related to [X] by 50%"]

## Assumptions

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right assumptions based on reasonable defaults
  chosen when the feature description did not specify certain details.
-->

- [Assumption about target users, e.g., "Users have stable internet connectivity"]
- [Assumption about scope boundaries, e.g., "Mobile support is out of scope for v1"]
- [Assumption about data/environment, e.g., "Existing authentication system will be reused"]
- [Dependency on existing system/service, e.g., "Requires access to the existing user profile API"]
# Feature Specification: Retrieval Lab and Evidence Dashboard

**Feature Branch**: `002-advanced-retrieval-workbench`

**Created**: 2026-12-12

**Status**: Implemented; acceptance pending corpus refresh and judged evaluation

**Input**: User description: "Implement the full Module 1 advanced retrieval engine and design the frontend using TypeScript and React."

## User Scenarios & Testing

### User Story 1 - Search With Traceable Retrieval Modes (Priority: P1)

As a financial researcher, I can run dense, sparse, hybrid, and reranked retrieval over one consistent filing corpus and see why each result was returned.

**Why this priority**: A comparable retrieval engine is the core deliverable of Module 1.

**Independent Test**: Offline tests with fake vector and sparse stores verify filters, candidate lists, deterministic fusion, rank metadata, and scores.

**Acceptance Scenarios**:

1. **Given** one query and selected retrieval mode, **When** search runs, **Then** the response contains ordered evidence, source metadata, stage timings, applied filters, and component ranks where relevant.
2. **Given** multiple entities or periods, **When** search runs, **Then** constraints are preserved for each subquery and results are merged without losing provenance.
3. **Given** no matching evidence, **When** search runs, **Then** the response is empty with an explicit status instead of falling back to unfiltered results.

### User Story 2 - Reproducible Retrieval Evaluation (Priority: P1)

As a maintainer, I can evaluate retrieval separately from generation on versioned queries and relevance judgments, so I can compare configurations without model-answer variance.

**Why this priority**: Retrieval quality cannot be improved or credibly showcased without a reproducible baseline.

**Independent Test**: A deterministic fixture corpus and graded qrels produce known Recall@k, MRR, and NDCG values and a machine-readable report.

**Acceptance Scenarios**:

1. **Given** a valid dataset, **When** dense, BM25, hybrid, and reranked runs are evaluated, **Then** every query records results, filters, configuration, errors, and stage timings.
2. **Given** relevant evidence identifiers and graded relevance, **When** evaluation completes, **Then** macro Recall@5, Recall@10, MRR, and NDCG@10 are calculated reproducibly.
3. **Given** missing or incomplete judgments, **When** evaluation runs, **Then** the query is marked unjudged and excluded from relevance metrics rather than treated as a retrieval failure.

### User Story 3 - Inspect and Improve Evidence in a Web Workbench (Priority: P1)

As a portfolio reviewer or researcher, I can use a browser-based retrieval lab to try a query, compare retrieval modes, apply filing filters, and inspect cited evidence and benchmark status.

**Why this priority**: The project must be understandable and demonstrable beyond source code.

**Independent Test**: The web client builds with TypeScript and uses mocked API responses in frontend tests; manual smoke test covers query, mode, filters, empty/error states, and responsive layout.

**Acceptance Scenarios**:

1. **Given** a running API, **When** a user submits a query and filters, **Then** ranked evidence cards show filing, section, score, stage, and excerpt.
2. **Given** the API or vector store is unavailable, **When** the dashboard loads or searches, **Then** it shows a useful service/error state and does not display fabricated results.
3. **Given** a benchmark report exists, **When** the user opens the evaluation view, **Then** the dashboard shows its corpus/dataset identity, metrics, coverage, and caveats.

### User Story 4 - Safe Index Refresh and Consistent Sparse/Dense Corpora (Priority: P1)

As a maintainer, I can build and validate a new index snapshot before replacing a source's live evidence, so ingestion failures do not erase the last usable data and dense/sparse results refer to the same chunks.

**Why this priority**: The existing BM25 artifact and Qdrant corpus previously had zero shared chunk IDs.

**Independent Test**: Fake-store ingestion tests verify old evidence remains after parse/embed/upsert failure and stale chunks are removed only after a successful replacement.

**Acceptance Scenarios**:

1. **Given** a source whose replacement fails, **When** ingestion stops, **Then** the previously indexed source remains queryable.
2. **Given** a completed index build, **When** corpus validation runs, **Then** duplicate IDs, missing payload fields, and dense/sparse ID mismatch are reported and prevent promotion.
3. **Given** an evaluation run, **When** it starts, **Then** one immutable corpus/index snapshot identifier is recorded for all retrieval modes.
4. **Given** a seed query without evidence-level qrels, **When** a reviewer inspects the retrieved passages, **Then** they can assign graded relevance to exact evidence IDs and save their review without inventing labels.
5. **Given** reviewed queries exist, **When** a maintainer starts evaluation from the workbench, **Then** the UI shows progress and the saved report for the selected corpus snapshot.

### Edge Cases

- Empty corpora, empty queries, duplicate chunk IDs, zero-score BM25 results, and no judged queries are handled without crashes or misleading metrics.
- A multi-entity or multi-period question retains each requested entity/period constraint; unknown entities never silently remove a requested filter.
- A reranker/model is unavailable or its local model is missing; non-reranked modes remain usable and the reranked mode returns an explicit error.
- HTML table extraction has missing or malformed markup; source text remains available with an extraction warning and provenance.
- A search request is interrupted or times out; the API returns a structured error and timing data for completed stages.

## Requirements

### Functional Requirements

- **FR-001**: The system MUST expose dense, sparse, hybrid, and reranked retrieval as distinct modes over a corpus whose dense and sparse evidence IDs are validated as aligned.
- **FR-002**: The system MUST support normalized ticker, filing form, fiscal year/period, section, and filing-date constraints consistently across dense and sparse retrieval.
- **FR-003**: The system MUST preserve source provenance, filing metadata, section, chunk identity/version, and extraction warnings in indexed payloads and result responses.
- **FR-004**: The system MUST derive stable source/chunk IDs and stage replacement data before removing superseded evidence.
- **FR-005**: The system MUST record candidate depth, RRF configuration, component ranks/scores, reranker identity, filters, corpus snapshot, errors, and per-stage latency.
- **FR-006**: The system MUST validate evaluation datasets and calculate Recall@5, Recall@10, MRR, and NDCG@10 from graded evidence judgments.
- **FR-007**: The system MUST save structured per-query evaluation output separately from answer generation.
- **FR-008**: The system MUST expose health, retrieval, dataset/evaluation status, and evaluation report endpoints for a browser client.
- **FR-009**: The web client MUST be implemented in TypeScript and React and support retrieval mode selection, filters, evidence inspection, evaluation metrics, service states, and responsive layout.
- **FR-010**: The system MUST use offline unit tests for ranking/metrics/schema/UI behavior and integration tests with explicit Qdrant/Ollama prerequisites.
- **FR-011**: The system MUST NOT claim benchmark relevance quality for queries without reviewed evidence judgments.
- **FR-012**: Table extraction MUST preserve row/column labels and source context where the input table exposes structured HTML.
- **FR-013**: The system MUST support parent-context expansion and multi-entity/period query decomposition while retaining original child evidence identity and filters.
- **FR-014**: A reviewer MUST be able to inspect candidate evidence and save explicit graded judgments against stable evidence IDs; unreviewed queries MUST remain unjudged.
- **FR-015**: The API and React workbench MUST expose evaluation query review, a bounded evaluation run, progress/status, and the resulting report.
- **FR-016**: The Docker profile MUST use the validated metadata-rich corpus and its matching BM25 snapshot by default, with a documented override for another local collection.

### Key Entities

- **Evidence chunk**: Stable identifier, source identity, filing metadata, section/location, prose/table type, content, and parser/chunker version.
- **Corpus snapshot**: A versioned set of evidence IDs with dense and sparse index identity and build configuration.
- **Evaluation query**: Query text, category, filters, judged relevant evidence IDs and graded relevance, annotation status, and notes.
- **Retrieval run**: Query/mode/configuration/snapshot, ranked results, component ranks/scores, timings, status, and errors.
- **Evaluation report**: Dataset version, snapshot, run configuration, per-query metrics, macro metrics, coverage, and caveats.

## Success Criteria

### Measurable Outcomes

- **SC-001**: On a pinned snapshot, all retrieval modes return traceable result records; dense/BM25 ID alignment validation passes before hybrid evaluation.
- **SC-002**: Metric results match hand-calculated fixtures for Recall@5, Recall@10, MRR, and NDCG@10.
- **SC-003**: Failed-ingestion tests demonstrate that prior source evidence is retained when parsing, embedding, or replacement upsert fails.
- **SC-004**: Every eligible evaluation query has a structured per-query result with filters, snapshot, configuration, latency, and candidate IDs; unjudged queries are visibly excluded.
- **SC-005**: A reviewer can use the React web client to run at least one search mode, filter by ticker/form, inspect evidence provenance, and view evaluation coverage and metrics.
- **SC-006**: The React production build and Python unit suite pass; service-backed integration tests report their prerequisites and status.
- **SC-007**: A reviewer can save a judgment from the UI and run evaluation without editing JSON files; tests prove those labels are the only labels counted in relevance metrics.
- **SC-008**: The default Docker profile reports the v2 snapshot ID and aligned 11,712 dense/sparse evidence records.

## Assumptions

- The first supported corpus remains the local SEC HTML filing dataset and the existing local Qdrant/Ollama setup.
- Existing indexed data and BM25 pickle artifacts are preserved; new snapshots use explicit, versioned names until validated.
- Existing 13 questions are seed records, not a statistically sufficient or human-adjudicated benchmark. Relevance metrics only include queries with actual evidence judgments.
- The first frontend is a local portfolio/demo workbench; authentication, tenant separation, public hosted deployment, and Module 4 security controls are outside scope.
- Query decomposition is deterministic for entity/period comparison patterns in this release; it does not claim general LLM query rewriting.
- Cross-encoder models may require a one-time download; non-reranked retrieval remains usable if the model is unavailable.
