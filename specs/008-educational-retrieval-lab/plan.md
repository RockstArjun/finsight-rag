# Implementation Plan: Educational Retrieval Lab, Licensing & Spec-Driven Learning Path

**Branch**: `codex/008-educational-retrieval-lab` | **Date**: 2026-12-18  
**Spec**: [spec.md](./spec.md)

## Summary

Deliver **Spec Kit Feature `008`** in two cleanly scoped increments on branch `codex/008-educational-retrieval-lab`:
- **Phase 0 — Educational Open-Source Foundation**: Add the `FinSight Educational & Non-Commercial Software License` `LICENSE` (with optional PolyForm Noncommercial 1.0.0 reference in `docs/LEARNING_PATH.md`), `NOTICE` attribution file recognizing **Arjun Chauhan** (`https://github.com/RockstArjun` & `https://www.linkedin.com/in/rockstarjun/`), wire license & creator metadata into `pyproject.toml`, FastAPI OpenAPI (`openapi.py` / `main.py`), `README.md`, and author `docs/LEARNING_PATH.md` teaching both the folder-by-folder architecture and the Spec Kit vibe-coding methodology.
- **Phase 1 — Interactive Visual Retrieval Lab**: Add a tenant-safe `GET /api/v1/retrieval/corpus` inspection API, global persistent `Learn Mode` context + `<LearnBanner />` + topbar toggle + sidebar creator attribution in React, and transform Retrieval Lab into a self-explanatory learning sandbox featuring **Compare A vs B** with rank-shift badges, a clickable 5-stage **Live Pipeline Diagram**, **Guided Lesson Presets**, and a collapsible **Corpus & Chunk Inspector**. Also resolve the 1 pre-existing Oxlint warning in `web/src/features/admin/AdminPage.tsx`.

## Technical Context & Constitution Check

- **Python 3.11+ / FastAPI / Pydantic v2**: Uses `src/finsight/api/` typed contracts (`schemas.py`, `routes.py`, `services.py`) with `Annotated[..., Query(...)]` plain Python defaults matching Ruff `B008` and direct unit-test invocation compatibility.
- **React 19 + TypeScript + Vite + Vitest**: Follows FinSight Obsidian design tokens (`var(--accent)`, `var(--fs-*)`, `Manrope` / `DM Sans` / `DM Mono`) without hardcoding stray theme colors.
- **Principle I (Evidence-Grounded)**: Corpus Inspector and Rank-Shift badges surface exact source chunks, metadata, and scores without synthesis fabrication.
- **Principle II (Testable Retrieval Quality)**: All new backend corpus logic and frontend compare/pipeline/learn UI behaviors are unit tested offline (`pytest` + `vitest`) above coverage gates.
- **Principle III (Secure Document Boundaries)**: `GET /api/v1/retrieval/corpus` enforces `_PERM_RETRIEVAL_READ` RBAC (`retrieval:read`) and `visibility_matches(metadata, principal.org_id)` so one org's private documents never leak to another.
- **Principle IV & V (Narrow Boundaries & Observable Workflows)**: Reads from existing `BM25Index` snapshot under lock; gracefully degrades when BM25 is absent; preserves `X-Correlation-ID` and trace instrumentation.

## Planned File Changes

- **Root & Docs**: `LICENSE`, `NOTICE`, `pyproject.toml`, `README.md`, `docs/LEARNING_PATH.md`
- **Spec Kit Artifacts**: `specs/008-educational-retrieval-lab/{spec.md,plan.md,research.md,data-model.md,quickstart.md,tasks.md,contracts/retrieval-corpus.md,checklists/requirements.md}`, `.specify/feature.json`
- **Backend**: `src/finsight/api/{schemas.py,services.py,routes.py,openapi.py,main.py}`
- **Frontend**: `web/src/shared/{learn/learnContext.tsx,components/LearnBanner.tsx,components/AppShell.tsx,api/types.ts,api/client.ts}`, `web/src/app/App.tsx`, `web/src/features/retrieval/{lessons.ts,RetrievalPage.tsx,components/CompareView.tsx,components/RetrievalPipelineDiagram.tsx,components/CorpusExplorer.tsx}`, `web/src/features/admin/AdminPage.tsx`, `web/src/styles.css`
- **Tests**: `tests/unit/test_corpus_explorer.py`, `tests/unit/test_openapi_docs.py`, `web/src/features/retrieval/RetrievalPage.test.tsx`, `web/src/app/App.test.tsx`
