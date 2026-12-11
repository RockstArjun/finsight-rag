# Feature Specification: Deterministic Filing Chunks

**Feature Branch**: `codex/module-1-retrieval-foundation`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Start Module 1 with Spec Kit and create test suites; improve advanced retrieval foundation based on the current repository."

## User Scenarios & Testing

### User Story 1 - Reproducible Filing Ingestion (Priority: P1)

As a maintainer, I can reprocess an unchanged filing and retain the same chunk identities, so reruns update the same indexed evidence instead of creating duplicate records.

**Why this priority**: Reproducible identity is required before hybrid retrieval and evaluation can be trusted.

**Independent Test**: Chunk the same filing elements twice and verify identical IDs and metadata; change source or content and verify identity changes.

**Acceptance Scenarios**:

1. **Given** an unchanged filing and chunking configuration, **When** it is chunked repeatedly, **Then** each corresponding chunk has the same stable identity.
2. **Given** a filing with changed source identity or chunk content, **When** it is chunked, **Then** affected chunks receive different identities.

### User Story 2 - Section-Accurate Evidence (Priority: P1)

As a financial researcher, I can retrieve chunks tagged with the section they came from, so evidence and citations do not mislabel later filing sections as the first section.

**Why this priority**: Section metadata is essential to relevant retrieval, filtering, and trustworthy citations.

**Independent Test**: Feed prose elements from two sections through the chunker and verify chunks retain their own section metadata and do not merge across section boundaries.

**Acceptance Scenarios**:

1. **Given** prose elements in two filing sections, **When** chunked, **Then** no output chunk combines text across a section boundary.
2. **Given** overlap is enabled, **When** a section boundary is reached, **Then** text from the previous section is not carried into the next section.

### User Story 3 - Table Chunk Identity (Priority: P2)

As a maintainer, I can reprocess a table and retain a stable identity while preserving its source metadata, so financial statement evidence is repeatable.

**Why this priority**: Tables are primary financial evidence and currently receive random IDs on every pass.

**Independent Test**: Chunk the same table element twice and verify stable ID, cleaned text, token count, and copied metadata.

**Acceptance Scenarios**:

1. **Given** an unchanged table and source metadata, **When** chunked repeatedly, **Then** the table chunk ID is stable.
2. **Given** a table from a different source file, **When** chunked, **Then** its ID differs even if its text is identical.

### Edge Cases

- An empty document list or a list without prose/table elements returns no chunks.
- A single prose element larger than the configured token limit is retained intact and is marked with its original section metadata.
- Missing `source_file` metadata uses a deterministic fallback based on available source metadata and content.
- Repeated identical prose elements at different chunk positions remain distinguishable by their position.
- A section label changing while buffered prose exists flushes the current chunk before accumulating the next section.

## Requirements

### Functional Requirements

- **FR-001**: The system MUST assign deterministic chunk IDs for equivalent source elements and chunking settings.
- **FR-002**: Chunk identity MUST change when source identity, chunk position/type, or normalized chunk content changes.
- **FR-003**: The system MUST preserve source metadata on every chunk without mutating the input metadata dictionary.
- **FR-004**: Prose chunks MUST contain text and metadata from one filing section only.
- **FR-005**: Prose overlap MUST NOT cross section boundaries.
- **FR-006**: Oversized prose elements MUST remain complete and preserve their source metadata.
- **FR-007**: Table chunks MUST retain stable identity and existing cleanup behavior.
- **FR-008**: Unit tests for these requirements MUST run without Docker, Ollama, network access, or SEC source downloads.

### Key Entities

- **Raw filing element**: Text, element type, and source metadata including source filename, ticker, document type, filing date, and section.
- **Chunk**: A prose or table retrieval unit with stable identity, text, token count, position, and copied source metadata.

## Success Criteria

### Measurable Outcomes

- **SC-001**: Repeated chunking of unchanged fixture inputs produces identical ordered chunk IDs in 100% of runs.
- **SC-002**: Every prose output chunk contains elements from exactly one section, and no overlap text crosses a section boundary.
- **SC-003**: Changing source identity or content changes the affected chunk ID in all tested cases.
- **SC-004**: The focused unit suite completes locally without requiring external services.

## Assumptions

- Input `source_file` is the current stable source identity; accession-number identity can replace it when ingestion metadata is enriched.
- IDs are internal persisted identifiers; this feature does not migrate existing Qdrant points or BM25 artifacts.
- Chunking parameters and algorithm version are included in identity so intentional chunking changes do not silently collide with old chunks.
- Stable IDs do not by themselves make destructive replacement ingestion transactional; pipeline replacement safety remains a separate follow-up.
