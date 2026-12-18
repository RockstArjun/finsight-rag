-- Idempotent baseline schema for FinSight Modules 3, 4, and 5 inside the single `finsight` DB.
-- Supports optional `{{prefix}}` substitution for isolated live PostgreSQL integration tests.

CREATE TABLE IF NOT EXISTS {{prefix}}agent_runs (
    run_id              UUID PRIMARY KEY,
    org_id              TEXT NOT NULL DEFAULT '__local__',
    user_id             TEXT,
    idempotency_key     TEXT NOT NULL,
    request_fingerprint TEXT NOT NULL,
    workflow            TEXT NOT NULL,
    request             JSONB NOT NULL,
    status              TEXT NOT NULL,
    trace               JSONB NOT NULL DEFAULT '[]'::jsonb,
    evidence            JSONB NOT NULL DEFAULT '[]'::jsonb,
    calculations        JSONB NOT NULL DEFAULT '[]'::jsonb,
    answer              TEXT NOT NULL DEFAULT '',
    error               TEXT,
    created_at          TIMESTAMPTZ NOT NULL,
    updated_at          TIMESTAMPTZ NOT NULL,
    CONSTRAINT {{prefix}}agent_runs_status_check CHECK (status IN (
        'queued', 'running', 'retrieving', 'synthesizing', 'completed', 'failed', 'cancelled'
    ))
);
ALTER TABLE {{prefix}}agent_runs ADD COLUMN IF NOT EXISTS org_id TEXT NOT NULL DEFAULT '__local__';
ALTER TABLE {{prefix}}agent_runs ADD COLUMN IF NOT EXISTS user_id TEXT;
ALTER TABLE {{prefix}}agent_runs DROP CONSTRAINT IF EXISTS {{prefix}}agent_runs_idempotency_key_key;
CREATE UNIQUE INDEX IF NOT EXISTS {{prefix}}agent_runs_org_idem_idx
    ON {{prefix}}agent_runs (org_id, idempotency_key);
CREATE INDEX IF NOT EXISTS {{prefix}}agent_runs_org_created_idx
    ON {{prefix}}agent_runs (org_id, created_at DESC);
CREATE INDEX IF NOT EXISTS {{prefix}}agent_runs_status_idx ON {{prefix}}agent_runs (status)
    WHERE status NOT IN ('completed', 'failed', 'cancelled');
CREATE INDEX IF NOT EXISTS {{prefix}}agent_runs_created_at_idx
    ON {{prefix}}agent_runs (created_at DESC);

CREATE TABLE IF NOT EXISTS {{prefix}}organizations (
    org_id                    UUID PRIMARY KEY,
    slug                      TEXT NOT NULL UNIQUE,
    name                      TEXT NOT NULL,
    is_active                 BOOLEAN NOT NULL DEFAULT TRUE,
    daily_retrieval_limit     INTEGER NOT NULL DEFAULT 500,
    daily_chat_limit          INTEGER NOT NULL DEFAULT 100,
    daily_agent_run_limit     INTEGER NOT NULL DEFAULT 50,
    agent_run_retention_days  INTEGER NOT NULL DEFAULT 30,
    created_at                TIMESTAMPTZ NOT NULL,
    updated_at                TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS {{prefix}}users (
    user_id        UUID PRIMARY KEY,
    org_id         UUID NOT NULL REFERENCES {{prefix}}organizations(org_id),
    email          TEXT NOT NULL UNIQUE,
    password_hash  TEXT NOT NULL,
    role           TEXT NOT NULL CHECK (role IN ('viewer', 'analyst', 'admin')),
    is_active      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ NOT NULL,
    updated_at     TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS {{prefix}}api_keys (
    key_id              UUID PRIMARY KEY,
    org_id              UUID NOT NULL REFERENCES {{prefix}}organizations(org_id),
    created_by_user_id  UUID REFERENCES {{prefix}}users(user_id),
    name                TEXT NOT NULL,
    key_prefix          TEXT NOT NULL UNIQUE,
    key_hash            TEXT NOT NULL UNIQUE,
    role                TEXT NOT NULL CHECK (role IN ('viewer', 'analyst', 'admin')),
    expires_at          TIMESTAMPTZ,
    revoked_at          TIMESTAMPTZ,
    last_used_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS {{prefix}}documents (
    document_id          UUID PRIMARY KEY,
    org_id               UUID NOT NULL REFERENCES {{prefix}}organizations(org_id),
    uploaded_by_user_id  UUID REFERENCES {{prefix}}users(user_id),
    title                TEXT NOT NULL,
    filename             TEXT NOT NULL,
    ticker               TEXT,
    doc_type             TEXT NOT NULL DEFAULT 'PRIVATE',
    checksum             TEXT NOT NULL,
    chunk_count          INTEGER NOT NULL DEFAULT 0,
    status               TEXT NOT NULL CHECK (
        status IN ('active', 'deleting', 'deleted', 'failed')
    ),
    created_at           TIMESTAMPTZ NOT NULL,
    updated_at           TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS {{prefix}}documents_org_created_idx
    ON {{prefix}}documents (org_id, created_at DESC);

CREATE TABLE IF NOT EXISTS {{prefix}}quota_usage (
    org_id      UUID NOT NULL REFERENCES {{prefix}}organizations(org_id),
    usage_date  DATE NOT NULL,
    metric      TEXT NOT NULL CHECK (metric IN ('retrieval', 'chat', 'agent_run')),
    used_count  INTEGER NOT NULL DEFAULT 0,
    updated_at  TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (org_id, usage_date, metric)
);

CREATE TABLE IF NOT EXISTS {{prefix}}audit_events (
    event_id       UUID PRIMARY KEY,
    org_id         UUID REFERENCES {{prefix}}organizations(org_id),
    actor_type     TEXT NOT NULL CHECK (
        actor_type IN ('user', 'api_key', 'anonymous', 'system')
    ),
    actor_id       TEXT NOT NULL,
    action         TEXT NOT NULL,
    resource_type  TEXT NOT NULL,
    resource_id    TEXT,
    outcome        TEXT NOT NULL CHECK (outcome IN ('allowed', 'denied', 'failed')),
    metadata       JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at     TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS {{prefix}}audit_events_org_created_idx
    ON {{prefix}}audit_events (org_id, created_at DESC);

CREATE TABLE IF NOT EXISTS {{prefix}}telemetry_traces (
    trace_id               TEXT PRIMARY KEY,
    correlation_id         TEXT NOT NULL,
    org_id                 TEXT NOT NULL,
    user_id                TEXT,
    operation              TEXT NOT NULL,
    endpoint               TEXT NOT NULL,
    status                 TEXT NOT NULL CHECK (status IN ('ok', 'error', 'cancelled')),
    error_category         TEXT,
    duration_ms            DOUBLE PRECISION NOT NULL,
    input_tokens           INTEGER NOT NULL DEFAULT 0,
    output_tokens          INTEGER NOT NULL DEFAULT 0,
    total_tokens           INTEGER NOT NULL DEFAULT 0,
    cost_usd               DOUBLE PRECISION NOT NULL DEFAULT 0,
    retry_count            INTEGER NOT NULL DEFAULT 0,
    fallback_used          BOOLEAN NOT NULL DEFAULT FALSE,
    citation_count         INTEGER NOT NULL DEFAULT 0,
    invalid_citation_count INTEGER NOT NULL DEFAULT 0,
    citation_coverage      DOUBLE PRECISION NOT NULL DEFAULT 0,
    evidence_count         INTEGER NOT NULL DEFAULT 0,
    attributes             JSONB NOT NULL DEFAULT '{}'::jsonb,
    started_at             TIMESTAMPTZ NOT NULL,
    ended_at               TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS {{prefix}}telemetry_traces_org_started_idx
    ON {{prefix}}telemetry_traces (org_id, started_at DESC);
CREATE INDEX IF NOT EXISTS {{prefix}}telemetry_traces_org_corr_idx
    ON {{prefix}}telemetry_traces (org_id, correlation_id);

CREATE TABLE IF NOT EXISTS {{prefix}}telemetry_spans (
    span_id         TEXT PRIMARY KEY,
    trace_id        TEXT NOT NULL REFERENCES {{prefix}}telemetry_traces(trace_id) ON DELETE CASCADE,
    parent_span_id  TEXT,
    org_id          TEXT NOT NULL,
    name            TEXT NOT NULL,
    kind            TEXT NOT NULL,
    status          TEXT NOT NULL CHECK (status IN ('ok', 'error', 'cancelled')),
    duration_ms     DOUBLE PRECISION NOT NULL,
    attributes      JSONB NOT NULL DEFAULT '{}'::jsonb,
    started_at      TIMESTAMPTZ NOT NULL,
    ended_at        TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS {{prefix}}telemetry_spans_trace_idx
    ON {{prefix}}telemetry_spans (trace_id, started_at ASC);

CREATE TABLE IF NOT EXISTS {{prefix}}telemetry_alert_rules (
    org_id                    TEXT PRIMARY KEY,
    max_p95_latency_ms        DOUBLE PRECISION NOT NULL DEFAULT 5000.0,
    max_error_rate_pct        DOUBLE PRECISION NOT NULL DEFAULT 10.0,
    max_fallback_rate_pct     DOUBLE PRECISION NOT NULL DEFAULT 25.0,
    min_citation_coverage_pct DOUBLE PRECISION NOT NULL DEFAULT 50.0,
    max_daily_cost_usd        DOUBLE PRECISION NOT NULL DEFAULT 50.0,
    retention_days            INTEGER NOT NULL DEFAULT 30,
    updated_at                TIMESTAMPTZ NOT NULL
);
