# Data Model: AI Observability (Module 5)

All tables live inside the single `finsight` PostgreSQL database (`{prefix}` defaults to `""`, isolated in tests via `m5_test_*`).

## `telemetry_traces`
- `trace_id TEXT PRIMARY KEY` (32-hex W3C trace ID)
- `correlation_id TEXT NOT NULL`
- `org_id TEXT NOT NULL` (UUID or `"__local__"`)
- `user_id TEXT`
- `operation TEXT NOT NULL` (`retrieval.search`, `gateway.chat`, `agent.run`)
- `endpoint TEXT NOT NULL`
- `status TEXT NOT NULL CHECK (status IN ('ok', 'error', 'cancelled'))`
- `error_category TEXT`
- `duration_ms DOUBLE PRECISION NOT NULL`
- `input_tokens INTEGER NOT NULL DEFAULT 0`
- `output_tokens INTEGER NOT NULL DEFAULT 0`
- `total_tokens INTEGER NOT NULL DEFAULT 0`
- `cost_usd DOUBLE PRECISION NOT NULL DEFAULT 0`
- `retry_count INTEGER NOT NULL DEFAULT 0`
- `fallback_used BOOLEAN NOT NULL DEFAULT FALSE`
- `citation_count INTEGER NOT NULL DEFAULT 0`
- `invalid_citation_count INTEGER NOT NULL DEFAULT 0`
- `citation_coverage DOUBLE PRECISION NOT NULL DEFAULT 0`
- `evidence_count INTEGER NOT NULL DEFAULT 0`
- `attributes JSONB NOT NULL DEFAULT '{}'::jsonb`
- `started_at TIMESTAMPTZ NOT NULL`
- `ended_at TIMESTAMPTZ NOT NULL`
- Indexes: `(org_id, started_at DESC)`, `(org_id, correlation_id)`

## `telemetry_spans`
- `span_id TEXT PRIMARY KEY` (16-hex OTel span ID)
- `trace_id TEXT NOT NULL REFERENCES telemetry_traces(trace_id) ON DELETE CASCADE`
- `parent_span_id TEXT`
- `org_id TEXT NOT NULL`
- `name TEXT NOT NULL`
- `kind TEXT NOT NULL` (`request`, `retrieval`, `rerank`, `workflow`, `provider`, `citation`, `tool`)
- `status TEXT NOT NULL CHECK (status IN ('ok', 'error', 'cancelled'))`
- `duration_ms DOUBLE PRECISION NOT NULL`
- `attributes JSONB NOT NULL DEFAULT '{}'::jsonb`
- `started_at TIMESTAMPTZ NOT NULL`
- `ended_at TIMESTAMPTZ NOT NULL`
- Index: `(trace_id, started_at ASC)`

## `telemetry_alert_rules`
- `org_id TEXT PRIMARY KEY`
- `max_p95_latency_ms DOUBLE PRECISION NOT NULL DEFAULT 5000.0`
- `max_error_rate_pct DOUBLE PRECISION NOT NULL DEFAULT 10.0`
- `max_fallback_rate_pct DOUBLE PRECISION NOT NULL DEFAULT 25.0`
- `min_citation_coverage_pct DOUBLE PRECISION NOT NULL DEFAULT 50.0`
- `max_daily_cost_usd DOUBLE PRECISION NOT NULL DEFAULT 50.0`
- `retention_days INTEGER NOT NULL DEFAULT 30`
- `updated_at TIMESTAMPTZ NOT NULL`
