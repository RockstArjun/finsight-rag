# Implementation Plan: Evaluation Learning Lab

**Branch**: `feat/010-evaluation-learning-lab` | **Date**: 2026-12-19 | **Spec**: [spec.md](spec.md)

## Summary

Upgrade `/evaluation` into a self-contained, 60fps interactive **Evaluation Learning Lab** while compacting `GET /api/v1/evaluation/report` from ~3.7 MB to ~15 KB and adding median/p95 latency summaries per mode.

## Technical Context

- **Backend**: Python 3.11, FastAPI (`src/finsight/api/schemas.py`, `src/finsight/api/services.py`), pure deterministic metrics (`src/finsight/evaluation/metrics.py`).
- **Frontend**: React 19 + TypeScript (`web/src/features/evaluation/`), Framer Motion (`MotionConfig reducedMotion="user"`), procedural Web Audio (`useSound()`), FinSight Obsidian tokens (`web/src/theme/tokens.css`).
- **Testing**: `pytest --cov-branch >= 75%`, `vitest --coverage >= 75/75/65/60`, `ruff`, `oxlint`, `tsc -b`, Prettier.
- **Deployment**: Full Docker Compose build (`npm run up:build`) to update both `finsight-api` and `finsight-web` while retaining Floci RDS/Redis secrets wiring.

## Constitution Check

- **I. Evidence-Grounded Financial Answers**: Preserved; qrels remain human-verified (`reviewed_evidence` / `reviewed_no_relevant`), drafts quarantined from benchmark denominators.
- **II. Testable Retrieval Quality**: Enhanced directly via parity-verified TypeScript metric math (`metricsMath.ts`), 4-mode benchmark visualization, and per-query error analysis table.
- **III. Secure Document Boundaries**: Preserved; `/api/v1/evaluation/*` endpoints stay behind RBAC (`evaluation:read`, `evaluation:write`, `evaluation:run`).
- **IV. Provider and Storage Boundaries**: 1-click BM25 fallback keeps evaluation inspection functional offline without Ollama.
- **V. Observable, Recoverable, Reviewable Workflows**: Report compaction adds `median_latency_ms`, `p95_latency_ms`, and `error_count` per mode without altering persisted `latest.json` files on disk.
- **VI. Beginner-Friendly Educational Clarity & Attribution**: Follows `AGENTS.md` strictly—plain English intuition first, formula breakdown on demand, zero `Module N`/`Phase N` copy, synchronized Handbook & `LEARNING_NOTEBOOK.md`.

## Architecture Changes

1. **Backend Compaction (`src/finsight/api/services.py`, `schemas.py`)**:
   - Project each run's `queries[]` to metadata + per-query metrics + `latency_ms` + `error` + `result_count`, stripping heavy passage `results` blobs and raw `candidate_ids`.
   - Compute `median_latency_ms`, `p95_latency_ms`, and `error_count` per run.
2. **Offline Parity Metrics Math (`web/src/features/evaluation/metricsMath.ts`)**:
   - Exact JS/TS port of `recall_at_k`, `reciprocal_rank`, `ndcg_at_k`, `score_query`, plus step-by-step DCG/IDCG term breakdown for UI teaching.
3. **Interactive Learning Lab UI (`web/src/features/evaluation/`)**:
   - `MetricPlayground.tsx`: 5-slot rankable & gradeable evidence simulator with 3 realistic presets and collapsible formula walkthrough.
   - `GradingRubricCard.tsx`: Color-coded 0–3 rubric guide with live candidate score preview.
   - `BenchmarkVisualizer.tsx`: GPU-animated `scaleX` horizontal comparison chart, metric tabs, Learn Mode tradeoff insight, filterable per-query cross-mode inspector with jump-to-review, and detailed summary cards.
   - `EvaluationPage.tsx`: Integrates `<LearnBanner>`, collapsible `MetricPlayground`, `GradingRubricCard`, `BenchmarkVisualizer`, Framer Motion, Web Audio cues, and preserves all Human Review + BM25 fallback workflows.
