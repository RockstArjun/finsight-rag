# Feature Specification: AI Observability (Module 5)

**Feature Branch**: `codex/module-5-ai-observability`  
**Created**: 2026-12-18  
**Status**: Approved Design  

## User Scenarios & Testing

### User Story 1 - End-to-End Request & Pipeline Tracing (Priority: P1)
An analyst or admin runs a retrieval search, AI gateway stream, or agent workflow and inspects the complete correlated trace from HTTP request (`X-Correlation-ID`) through retrieval, reranker, workflow transitions, provider attempts/fallbacks, and deterministic citation validation.

### User Story 2 - Failure & Fallback Attribution (Priority: P1)
When a primary provider fails or times out and the gateway retries or falls back, each provider attempt is captured as a separate span with outcome, latency, error category, and fallback flag so engineers can pinpoint failing providers without exposing secrets or raw prompts.

### User Story 3 - Tenant-Scoped Dashboard, Threshold Alerts & OTLP Export (Priority: P1)
Analysts and admins inspect reconciled summary metrics (total traces, p50/p95 latency, per-stage latencies, error/fallback rates, tokens, estimated USD cost, average citation coverage, and active threshold alerts) for their own organization in the React **Observability** dashboard and can export W3C/OTLP JSON per trace or optionally push to an OTLP collector. Admins update per-org alert thresholds and purge expired telemetry. Viewers receive `403`.

## Requirements
- **OBS-001**: Propagate/generate `X-Correlation-ID` on every HTTP request and attach it + `trace_id` to traces, search responses, chat terminal events, and agent run snapshots.
- **OBS-002**: Store `telemetry_traces`, `telemetry_spans`, and `telemetry_alert_rules` in the single `finsight` PostgreSQL database (or thread-safe `InMemoryTelemetryRepository` in offline unit tests).
- **OBS-003**: Redact secrets, tokens, passwords, keys, DSNs, raw prompts/queries, and raw filing text (`sanitize_telemetry_attributes` + `query_fingerprint`).
- **OBS-004**: Validate inline `[ID <chunk_id>]` citations (`validate_citations`) and record `citation_count`, `invalid_citation_count`, `citation_coverage`, and `evidence_count`.
- **OBS-005**: Enforce RBAC (`observability:read` for `analyst`+`admin`, `observability:manage` for `admin`, `403` for `viewer`) and cross-tenant isolation (`404` on other org traces).
