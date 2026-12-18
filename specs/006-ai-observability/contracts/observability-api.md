# API Contracts: AI Observability (Module 5)

All routes live under `/api/v1/observability` and enforce `org_id` scoping.
- `observability:read`: allowed for `analyst` and `admin`; `viewer` receives `403`.
- `observability:manage`: allowed for `admin`; `viewer` and `analyst` receive `403`.

## Endpoints
- `GET /api/v1/observability/summary?hours=24` (`observability:read`)
  - Returns reconciled window metrics (`total_traces`, `error_count`, `error_rate_pct`, `fallback_count`, `fallback_rate_pct`, `retry_count`, `p50_latency_ms`, `p95_latency_ms`, `avg_latency_ms`, `stage_avg_ms`, `total_tokens`, `total_cost_usd`, `avg_citation_coverage_pct`, `invalid_citation_count`), `latest_eval_metrics`, `thresholds`, and evaluated `alerts`.
- `GET /api/v1/observability/traces?limit=50&status=&operation=&correlation_id=` (`observability:read`)
  - Returns sanitized `TelemetryTraceResponse[]` for caller's `org_id`.
- `GET /api/v1/observability/traces/{trace_id}` (`observability:read`)
  - Returns `{ "trace": ..., "spans": [...] }` or `404` if missing / owned by another org.
- `GET /api/v1/observability/traces/{trace_id}/otlp` (`observability:read`)
  - Returns OTLP `resourceSpans` JSON for `{trace_id}` or `404`.
- `PUT /api/v1/observability/thresholds` (`observability:manage`)
  - Updates org alert thresholds and `retention_days` (`1..3650`).
- `POST /api/v1/observability/purge` (`observability:manage`)
  - Purges telemetry older than `older_than_days` (default org `retention_days`) strictly for caller's `org_id`.
