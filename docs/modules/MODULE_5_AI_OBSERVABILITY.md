# Module 5 — AI Observability

**Status:** Implemented and verified on branch `codex/module-5-ai-observability`  
**Spec Kit Artifacts:** [spec.md](../../specs/006-ai-observability/spec.md), [plan.md](../../specs/006-ai-observability/plan.md), [data-model.md](../../specs/006-ai-observability/data-model.md), [contracts/observability-api.md](../../specs/006-ai-observability/contracts/observability-api.md), [tasks.md](../../specs/006-ai-observability/tasks.md)

## 1. Architecture Summary

Module 5 adds end-to-end tracing, privacy-preserving redaction, deterministic citation validation, OTLP-compatible export, configurable alerting thresholds, and a tenant-scoped React Observability dashboard on top of the existing single PostgreSQL `finsight` database:

- **Core Package (`src/finsight/observability/`)**:
  - `models.py`: `TelemetryTrace`, `TelemetrySpan`, `AlertThresholds`, `ActiveAlert`, `TelemetryStoreError`.
  - `redaction.py`: `sanitize_telemetry_attributes` strips passwords, tokens, keys, DSNs, raw prompts/queries, and filing content while `query_fingerprint` stores only a 12-character SHA-256 prefix and character length.
  - `citation_validator.py`: `validate_citations` checks inline `[ID <chunk_id>]` citations in generated answers against retrieved evidence IDs and calculates `valid_citation_count`, `invalid_citation_count`, and `citation_coverage`.
  - `context.py`: HTTP/async `contextvars` correlation IDs (`X-Correlation-ID`), thread-safe `TraceRecorder`, W3C/OTLP JSON payload builder (`to_otlp_payload`), and optional best-effort OTLP push (`OTEL_EXPORTER_OTLP_ENDPOINT`).
  - `repository.py` & `postgres_store.py`: `InMemoryTelemetryRepository` (for unit/security tests) and `PostgresTelemetryRepository` creating `telemetry_traces`, `telemetry_spans`, and `telemetry_alert_rules` in `finsight` (`table_prefix` isolation for live tests).
  - `service.py`: `ObservabilityService` computing window metrics (`p50`/`p95`/`avg` latency, per-stage latency averages, error/fallback/retry rates, token/cost totals, citation coverage) and evaluating alert thresholds cleanly.
- **API & Pipeline Instrumentation (`src/finsight/api/`, `src/finsight/runtime/`)**:
  - HTTP `X-Correlation-ID` middleware in `main.py`.
  - Instrumented `services.search` (`retrieval` / `rerank` spans + `trace_id`/`correlation_id`), `services.stream_research_chat` (retrieval + per-attempt provider/fallback spans + usage/cost + citation validation + SSE terminal metadata), and `services.start_agent_run` (`workflow`, `retrieval`, `tool`, `provider`, and `citation` spans persisted on completion/failure/cancellation).
  - `/api/v1/observability/{summary,traces,traces/{trace_id},traces/{trace_id}/otlp,thresholds,purge}` routes with strict `org_id` scoping (`404` across tenants).
- **React Dashboard (`web/src/features/observability/`)**:
  - `ObservabilityPage.tsx`: KPI metrics grid, active threshold alerts, per-stage latency breakdown bars, filterable trace explorer (`status`, `operation`, `X-Correlation-ID`), span waterfall timeline + OTLP JSON inspector, and admin threshold/purge controls.

## 2. RBAC & Retention Behavior

- **`viewer`**: `403 Forbidden` on observability endpoints and restricted view in the UI.
- **`analyst`**: `observability:read` (`summary`, `traces`, span waterfall, `otlp`) scoped to caller's `org_id`; `403` on threshold edits and purge.
- **`admin`**: `observability:read` + `observability:manage` (`PUT /observability/thresholds`, `POST /observability/purge`).
- **Default Retention & Redaction**: Default retention window is `30` days (`retention_days` configurable per org `1..3650`). Raw prompts, queries, filing bodies, API keys, passwords, JWT secrets, and PostgreSQL DSNs are never persisted in telemetry attributes.

## 3. Verification Recorded

- **Backend Ruff (`check` & strict `--select F,W,B,BLE,SIM102,S110,RUF059,PYI`)**: `All checks passed!`
- **Backend Full Pytest (`pytest -q --cov=src/finsight --cov-branch`)**: **198 passed**, 12 skipped (opt-in external/live tests), **86.09%** branch-aware coverage (75.0% gate). Observability coverage: `citation_validator.py` **100%**, `models.py` **100%**, `context.py` **97%**, `repository.py` **97%**, `service.py` **96%**, `redaction.py` **91%**, `postgres_store.py` **89%**.
- **Live PostgreSQL Integration (`test_agent_run_postgres.py`, `test_enterprise_postgres.py`, `test_observability_postgres.py` against `finsight`)**: **4 passed**.
- **Frontend (`web/`)**: `format:check` passed; `test:coverage` **10 files / 28 tests passed** (**85.2%** lines, **82.93%** statements, **73.71%** branches, **70.92%** functions; `ObservabilityPage.tsx` **82.02%**); `typecheck`, `lint` (0 errors), and `build` passed.
