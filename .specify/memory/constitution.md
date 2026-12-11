# FinSight RAG Constitution

## Core Principles

### I. Evidence-Grounded Financial Answers
Answers MUST be traceable to retrieved source material. Preserve filing provenance and section metadata through ingestion, retrieval, and citations. Generated content MUST NOT be represented as verified financial fact.

### II. Testable Retrieval Quality
Retrieval behavior MUST have deterministic automated tests and measurable evaluation cases. Changes to retrieval MUST be evaluated against relevance, coverage, latency, and regression risk.

### III. Secure Document Boundaries
Document access and filtering MUST fail closed when identity or tenant context is required. Secrets, local data, and one tenant's documents MUST NOT be exposed to another.

### IV. Provider and Storage Boundaries
Model, embedding, and vector-store integrations MUST remain behind narrow interfaces. Prefer local-first operation and explicit configuration; avoid coupling business behavior to one vendor.

### V. Observable, Recoverable, Reviewable Workflows
Ingestion and retrieval failures MUST be diagnosable with structured context. Reprocessing MUST be idempotent and MUST NOT destroy a previously usable index before replacement data is ready. Features MUST be delivered in bounded, reviewable increments.

## Additional Constraints

- Use Python 3.11+ and the existing `src/finsight` package structure.
- Keep raw filing artifacts and generated indexes out of source-control changes unless explicitly requested.
- Use deterministic identifiers for persisted chunks; preserve compatibility or document migration needs when identity rules change.
- Unit tests MUST run without Docker, Ollama, network access, or SEC downloads. Integration tests MUST state service prerequisites.
- Logs MUST NOT contain document contents, credentials, or provider secrets.

## Development Workflow

- Use GitHub Spec Kit for feature specifications, plans, and task breakdowns.
- Write focused tests for changed behavior and run the relevant suite before reporting implementation complete.
- Treat formatting, test failures, and data migrations as explicit work items; do not silently modify indexed user data.
- Keep public API and metadata changes documented.

## Governance

This constitution guides all FinSight changes. Each feature plan MUST identify relevant principles and any justified exception. Amendments MUST include a version bump, an updated amendment date, and a clear explanation of changes. Compliance MUST be reviewed when analyzing feature specifications and plans.

**Version**: 1.0.0 | **Ratified**: 2026-12-12 | **Last Amended**: 2026-12-12
