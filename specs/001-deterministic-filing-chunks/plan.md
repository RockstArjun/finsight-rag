# Implementation Plan: Deterministic Filing Chunks

**Branch**: `codex/module-1-retrieval-foundation` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification for stable chunk IDs and section-accurate metadata.

## Summary

Replace random chunk UUIDs with canonical UUIDs derived from a versioned SHA-256 digest of source identity, chunk type/position, chunking configuration, and content. This preserves Qdrant's UUID point-ID contract. Flush prose on section changes and scope overlap to a single section. Validate both chunkers with offline unit tests.

## Technical Context

**Language/Version**: Python 3.11+ (development runtime: Python 3.12)
**Primary Dependencies**: Existing `tiktoken`; Python standard library `hashlib` and `json`
**Storage**: Existing Qdrant/BM25 persisted indexes; no migration in this feature
**Testing**: pytest; deterministic tests use in-memory `RawDocument` fixtures
**Target Platform**: Local development and Python application runtime
**Project Type**: Python library/application
**Performance Goals**: ID generation should be negligible relative to tokenization; no external service calls in chunking
**Constraints**: Preserve source metadata; do not mutate raw inputs; no Docker/Ollama/SEC downloads required for unit tests
**Scale/Scope**: Prose/table chunker behavior; no retriever ranking, embedding, or index replacement changes

## Constitution Check

- Evidence grounding: pass; section/source metadata retained per chunk.
- Testable retrieval quality: pass; stable identity and section boundaries have deterministic unit tests.
- Secure document boundaries: pass; no access-control behavior changed.
- Provider/storage boundaries: pass; chunking remains service-independent.
- Observable/recoverable workflows: pass for chunk construction; transactional re-ingestion is explicitly out of scope.
- Small reviewable increments: pass; one bounded ingestion slice.

## Project Structure

```text
src/finsight/ingestion/chunkers.py
tests/unit/test_chunkers.py
specs/001-deterministic-filing-chunks/
  spec.md
  plan.md
  research.md
  data-model.md
  quickstart.md
  tasks.md
  checklists/requirements.md
```

**Structure Decision**: Use the existing `src/finsight/ingestion` package and `tests/unit` layout. No new runtime package or API surface is needed.

## Design

Chunk identity starts as a SHA-256 digest over canonical JSON with a `chunk-v1` identity version, source identity (`source_file`, ticker, document type, filing date), chunk type, chunk index, relevant chunking parameters, and exact chunk text. Its first 128 bits are formatted as a canonical UUID with RFC version/variant bits, matching Qdrant's point-ID contract while preserving deterministic collision-resistant IDs. Metadata is not included wholesale because future non-identity annotations should not churn IDs.

For prose, maintain an active section key with the buffer. When a document section changes, flush the active chunk and clear overlap before adding the new section. Existing size-based splitting and same-section token overlap remain. Oversized elements continue to be emitted intact. Tables remain one cleaned chunk per table and use source identity plus table position and cleaned text.

## Risks

- Existing indexed random UUIDs will not be updated by this change; a later explicit reindex/migration is needed to establish deterministic IDs for all stored records.
- IDs change when chunking parameters change. The versioned identity payload makes this behavior intentional and diagnosable.
- Exact-content hashing means text normalization changes produce new IDs; this is preferred to silently reusing stale vectors.

## Complexity Tracking

No constitution violations.
