# Feature Specification: Evaluation Learning Lab

**Feature Branch**: `feat/010-evaluation-learning-lab`  
**Created**: 2026-12-19  
**Status**: In Progress  
**Input**: Transform `/evaluation` into a beginner-friendly, interactive **Evaluation Learning Lab** featuring an offline **Metric Playground** (`Recall@5`, `MRR`, `nDCG@5`), a **Guided 0–3 Rubric + Live Score Preview**, an animated **4-Mode Benchmark Visualizer & Per-Query Explorer**, and a **~99.5% compacted `/api/v1/evaluation/report` payload** with median/p95 latency statistics.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Interactive Metric Playground (`P1`)
Learners visiting **Evaluation review** (`/evaluation`) can experiment hands-on with a 5-slot ranked evidence simulator completely offline—switching between curated failure/success presets (`Perfect Rank #1`, `Buried Answer (#4)`, `Reranker Rescue`), toggling relevance grades (`0..3`), reordering ranks (`↑` / `↓`), and adjusting corpus relevant chunk count—to see **Recall@5**, **MRR**, and **nDCG@5** recalculate instantaneously with plain-English intuition and live arithmetic traces.

**Why this priority**: Retrieval formulas (`(2^grade - 1) / log2(rank + 1)`, reciprocal rank, set recall) are intimidating as static text. Letting beginners move a winning chunk from Rank 4 to Rank 1 and immediately see MRR jump from `0.250` to `1.000` makes ranking quality intuitive in seconds.

**Independent Test**: Render `EvaluationPage` offline, switch to `Buried Answer (#4)` (`MRR = 0.250`), move the Grade-3 passage up to Rank #1, and confirm MRR updates to `1.000` and nDCG@5 increases deterministically; toggle `metricsMath.ts` unit tests against exact outputs from `src/finsight/evaluation/metrics.py`.

---

### User Story 2 — Animated 4-Mode Benchmark Visualizer & Per-Query Explorer (`P2`)
Learners and reviewers inspecting the **Retrieval Benchmark** section can compare `dense`, `sparse` (BM25), `hybrid` (RRF), and `reranked` across `Recall@5`, `Recall@10`, `MRR`, and `nDCG@10` using animated GPU-composited bars, `#1 Best` badges, median/p95 latency chips, Learn Mode tradeoff callouts, and a filterable per-query table (`eval_001`..`eval_013`) where clicking `"Inspect & grade ↑"` jumps straight to that query in Human Review.

**Why this priority**: `data/evaluation/reports/latest.json` already contains rich 4-mode benchmark runs and per-query scores, yet the previous UI only showed flat text boxes without visualizing latency vs. recall vs. precision tradeoffs or exposing per-query failure slices.

**Independent Test**: Render `EvaluationPage` with mocked multi-mode report runs (including compact `queries[]` and `median_latency_ms`), verify `#1 Best` and latency chips appear, switch metrics (`MRR` / `Recall@10`), filter per-query rows (`Reviewed` / `No relevant`), and click `"Inspect & grade ↑"` to select that query cleanly.

---

### User Story 3 — Guided 0–3 Grading Rubric & Live Score Preview (`P3`)
Human reviewers grading candidates inside Human Review see a color-coded **0–3 Relevance Rubric** alongside a **Live Score Preview** (`Recall@5`, `MRR`, `nDCG@10`) calculated immediately from their in-progress grades on the loaded candidate list, while draft vs. finalized rules stay clearly explained.

**Why this priority**: Connecting the mathematical rubric directly to the real chunk grading form helps reviewers build intuition without accidentally polluting published qrels before finalizing.

**Independent Test**: Select a query, change candidate `e1` relevance from unreviewed to `3 · Direct support`, and verify Live Score Preview updates immediately before saving/completing the review.

---

### User Story 4 — Compact & Latency-Enriched Report API + Offline BM25 Fallback (`P1`)
`GET /api/v1/evaluation/report` projects raw multi-megabyte benchmark files (`~3.7 MB`) into a lean summary response (`< 30 KB`) by stripping duplicated chunk text arrays while preserving per-query metrics, judgment statuses, error counts, `snapshot_id`, and computed `median_latency_ms` / `p95_latency_ms` per retrieval mode. Meanwhile, if host Ollama is offline when fetching live candidates, 1-click BM25 fallback continues to recover cleanly.

**Why this priority**: Transferring 3.7 MB of redundant passage prose on every `/evaluation` page visit adds noticeable latency and JSON parse work. Compacting the report keeps the lab instantaneous and 60fps while adding latency telemetry needed for honest quality-vs-speed comparison.

**Independent Test**: Run `tests/unit/test_evaluation_report.py` with a mock `latest.json` containing bulky `results` strings and verify `services.evaluation_report()` strips raw passage text, keeps `result_count`, computes `median_latency_ms` / `p95_latency_ms` / `error_count`, and handles missing reports cleanly.

## Requirements *(mandatory)*

- **FR-001**: Pure TypeScript functions in `web/src/features/evaluation/metricsMath.ts` MUST match `src/finsight/evaluation/metrics.py` (`recall_at_k`, `reciprocal_rank`, `ndcg_at_k`, `score_query`) identically.
- **FR-002**: `services.evaluation_report()` MUST remain backwards-compatible with existing fields (`status`, `dataset_version`, `coverage`, `metrics`, `caveats`, `runs`) while omitting full passage `results` strings and computing `median_latency_ms`, `p95_latency_ms`, `error_count`, `result_count`, and optional `snapshot_id`.
- **FR-003**: UI MUST wrap animations cleanly inside existing `MotionConfig`, animate only GPU-composited properties (`scaleX`, `opacity`, `y`), expose Web Audio cues synced with the global Sound toggle, and render cleanly without horizontal overflow across desktop, tablet, and mobile (`<= 640px`).
- **FR-004**: User-facing strings, comments surfaced in docs, and tests MUST NOT use `Module N` or `Phase N` staging labels.
- **FR-005**: Update Chapter 06 in `web/src/features/handbook/chapters/ragAndAiChapters.ts` and `docs/LEARNING_NOTEBOOK.md` to match the new Evaluation Learning Lab.

## Success Criteria *(mandatory)*

- **SC-001**: Live `GET /api/v1/evaluation/report` shrinks from `~3.7 MB` to `< 30 KB` while retaining all 4 retrieval modes and all 13 per-query metric slices.
- **SC-002**: All backend gates pass (`ruff` 0 errors, `sync_theme.py --check`, `bash -n`, `make test-coverage >= 75%`).
- **SC-003**: All frontend gates pass (`npm audit --audit-level=high`, `format:check`, `test:coverage >= 75/75/65/60`, `typecheck`, `lint`, `build`).
- **SC-004**: Live Docker stack rebuilt via `npm run up:build` serves `/evaluation` (`200 OK`), `/api/v1/evaluation/report` (`200 OK`, compact payload), and preserves Floci RDS + Redis connectivity.
