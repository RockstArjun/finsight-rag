# Implementation Plan: AI Observability (Module 5)

**Branch**: `codex/module-5-ai-observability` | **Date**: 2026-12-18

## Summary
Build `src/finsight/observability/` with W3C OTel-compatible `TraceRecorder`, `sanitize_telemetry_attributes`, `validate_citations`, `InMemoryTelemetryRepository`, `PostgresTelemetryRepository` (`finsight` DB), `ObservabilityService`, HTTP `X-Correlation-ID` middleware, RBAC-protected `/api/v1/observability/*` routes, end-to-end instrumentation in `search` / `stream_research_chat` / `start_agent_run`, and the React `ObservabilityPage` dashboard.

## Technical Constraints
- Single PostgreSQL database `finsight`; live integration tests isolate with `table_prefix="m5_test_..."` and drop tables on teardown.
- Zero extra Docker containers required; optional `OTEL_EXPORTER_OTLP_ENDPOINT` best-effort JSON export with 2s timeout.
- Telemetry errors must never break user-facing search, chat, or agent execution paths.
- Keep strict CI Ruff compliance (`B008` module-level `Depends`, `BLE001`, `S110`, `SIM102`, `RUF059`, `PYI034`) and `>=75%` branch coverage.
