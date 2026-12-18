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

### VI. Beginner-Friendly Educational Clarity & Attribution
FinSight is an open-source educational platform created by **Arjun Chauhan** (<https://github.com/RockstArjun>, <https://www.linkedin.com/in/rockstarjun/>) under the FinSight Educational & Non-Commercial Software License. Every capability SHOULD be discoverable and understandable by beginners through the public, unauthenticated Platform Handbook (`/handbook`), `docs/LEARNING_NOTEBOOK.md`, visual diagrams, and interactive labs—using clean engineering terminology without internal agent-staging labels (`Module N` / `Phase N`) in user-facing copy.

## Additional Constraints

- Use Python 3.11+ and the existing `src/finsight` package structure.
- Use a **single PostgreSQL database (`finsight`)** across application and migration workflows; test isolation MUST use table prefixes rather than separate databases.
- Keep raw filing artifacts, `.env`, secrets, and generated indexes out of source-control changes unless explicitly requested.
- Use deterministic identifiers for persisted chunks; preserve compatibility or document migration needs when identity rules change.
- Unit tests MUST run without Docker, Ollama, network access, or SEC downloads. Integration tests MUST state service prerequisites.
- Logs MUST NOT contain document contents, credentials, DSNs, or provider secrets.
- Starter demo accounts MUST be idempotently seeded only outside production (`FINSIGHT_ENV != production` unless explicitly overridden) and kept synchronized with the Platform Handbook.

## Development Workflow & Git Standards

- Follow all operating rules codified in [`AGENTS.md`](../../AGENTS.md) and [`CONTRIBUTING.md`](../../CONTRIBUTING.md).
- **Branch Naming**: Create all feature branches as `feat/<spec-or-slug>` and bug-fix branches as `fix/<slug>` from up-to-date `main`.
- **Commit Format**: Use Conventional Commits (`<type>(<scope>): <imperative summary>`).
- Use GitHub Spec Kit (`specs/00N-<slug>/`) for feature specifications, plans, contracts, and task breakdowns.
- Write focused tests for changed behavior and run full backend (`ruff`, `pytest --cov-branch >= 75%`, `sync_theme.py --check`) and frontend (`format:check`, `test:coverage`, `typecheck`, `lint`, `build`, `npm audit --audit-level=high`) gates before marking work ready.
- Update the public Platform Handbook (`web/src/features/handbook/handbookData.ts`) and `docs/LEARNING_NOTEBOOK.md` whenever architecture, permissions, or user-facing flows change.

## Governance

This constitution guides all FinSight changes. Each feature plan MUST identify relevant principles and any justified exception. Amendments MUST include a version bump, an updated amendment date, and a clear explanation of changes. Compliance MUST be reviewed when analyzing feature specifications and plans.

**Version**: 1.1.0 | **Ratified**: 2026-12-12 | **Last Amended**: 2026-12-18
