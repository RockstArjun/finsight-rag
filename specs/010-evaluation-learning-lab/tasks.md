# Tasks: Spec 010 — Evaluation Learning Lab

## Setup & Spec Kit
- [x] **T001** Create feature branch `feat/010-evaluation-learning-lab` off clean `main`.
- [x] **T002** Author Spec Kit `010` artifacts (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/evaluation-report.md`, `quickstart.md`, `tasks.md`).

## Backend Report Compaction & Latency Telemetry
- [x] **T003** Add `snapshot_id: str | None = None` to `EvaluationReport` in `src/finsight/api/schemas.py`.
- [x] **T004** Implement `_percentile()` and `_summarize_evaluation_runs()` in `src/finsight/api/services.py` to strip multi-MB candidate `results` blobs while preserving per-query summaries and computing `median_latency_ms`, `p95_latency_ms`, and `error_count`.
- [x] **T005** Add offline unit tests in `tests/unit/test_evaluation_report.py`.

## Frontend Pure Metrics Math & Types
- [x] **T006** Add `EvaluationRunQuery` & `EvaluationRunSummary` (plus optional `snapshot_id`) to `web/src/shared/api/types.ts`.
- [x] **T007** Implement `web/src/features/evaluation/metricsMath.ts` matching `src/finsight/evaluation/metrics.py` (`computeRecallAtK`, `computeReciprocalRank`, `computeNdcgAtK`, `scoreRankedList`, `explainPlaygroundSlots`) and verify parity in `web/src/features/evaluation/metricsMath.test.ts`.

## Interactive Evaluation Learning Lab UI & Styles
- [x] **T008** Build `web/src/features/evaluation/components/MetricPlayground.tsx` (presets, rank reorder, 0–3 pills, corpus relevant stepper, GPU-composited bars, formula walkthrough, sound cues).
- [x] **T009** Build `web/src/features/evaluation/components/GradingRubricCard.tsx` (0–3 visual rubric legend + live candidate score preview).
- [x] **T010** Build `web/src/features/evaluation/components/BenchmarkVisualizer.tsx` (metric switcher tabs, animated 4-mode `scaleX` comparison chart, `#1 Best` badges, median/p95 latency chips, Learn Mode tradeoff note, filterable per-query explorer with jump-to-review, and detailed summary cards).
- [x] **T011** Integrate all components cleanly into `web/src/features/evaluation/EvaluationPage.tsx` with `<LearnBanner>`, Web Audio feedback, Framer Motion entrance motion, and preserved offline BM25 fallback.
- [x] **T012** Add responsive FinSight Obsidian styles to `web/src/styles.css` (`1280px+`, `<= 960px`, `<= 640px`, zero horizontal overflow).
- [x] **T013** Expand `web/src/features/evaluation/EvaluationPage.test.tsx` to cover playground interactions, live rubric preview, benchmark visualizer, per-query jump, and zero `Module N` / `Phase N` strings.

## Documentation & Final Verification
- [x] **T014** Synchronize Chapter 06 in `web/src/features/handbook/chapters/ragAndAiChapters.ts` and update `docs/LEARNING_NOTEBOOK.md`.
- [x] **T015** Run all backend (`ruff`, `sync_theme.py --check`, `bash -n`, `make test-coverage`) and frontend (`npm audit`, `format:check`, `test:coverage`, `typecheck`, `lint`, `build`) quality gates.
- [x] **T016** Rebuild live Docker stack via `npm run up:build` and verify `/api/v1/health`, compact `/api/v1/evaluation/report` size/fields, and `http://127.0.0.1:5174/evaluation`.
