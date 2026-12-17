# Data Model: Controlled Agent Runtime

## RunRequest

- `workflow`: `"research"` | `"comparison"`
- `query`: 1–2000 non-whitespace characters
- `scopes`: tuple of up to `MAX_SCOPES` (`4`) scope dicts (`ticker`, `fiscal_year`, `filters`); `comparison` requires at least 2 scopes
- `calculations`: tuple of deterministic tool requests (`calculate_growth_rate` with `start_value`/`end_value`, or `calculate_margin` with `numerator`/`denominator`)
- `provider_id`, `model_id`: optional overrides validated against `gateway_provider_catalog()`
- `mode`: retrieval mode (default `"hybrid"`)
- `top_k`: `1..8` (`MAX_EVIDENCE_PER_SCOPE`)
- `max_steps`: `1..12` (`MAX_STEPS`)
- `deadline_seconds`: `1..300` (`MAX_RUNTIME_SECONDS`)
- `fingerprint()`: canonical sorted JSON string used for idempotency conflict detection across restarts

## AgentRun & Legal State Machine

- `run_id`: UUID string
- `status`: `queued` | `running` | `retrieving` | `synthesizing` | `completed` | `failed` | `cancelled`
- Legal transitions:
  - `queued` -> `running`, `cancelled`, `failed`
  - `running` -> `retrieving`, `synthesizing`, `completed`, `failed`, `cancelled`
  - `retrieving` -> `retrieving`, `synthesizing`, `completed`, `failed`, `cancelled`
  - `synthesizing` -> `completed`, `failed`, `cancelled`
  - `completed`, `failed`, `cancelled` -> terminal (no outgoing transitions)
- Mutable fields: `trace` (`sequence`, `phase`, `detail`), `evidence` (retrieved chunks tagged with `scope`), `calculations`, `answer`, `error`, `created_at`, `updated_at`
- Process-local controls: `cancel_event` (`threading.Event`), `on_change` callback

## PostgreSQL Table (`agent_runs`)

Created on first `PostgresRunRepository` initialization:

- `run_id` `UUID PRIMARY KEY`
- `idempotency_key` `TEXT NOT NULL UNIQUE`
- `request_fingerprint` `TEXT NOT NULL`
- `workflow` `TEXT NOT NULL`
- `request` `JSONB NOT NULL`
- `status` `TEXT NOT NULL` (CHECK constraint matches the 7 `RunStatus` values)
- `trace`, `evidence`, `calculations` `JSONB NOT NULL DEFAULT '[]'::jsonb`
- `answer` `TEXT NOT NULL DEFAULT ''`
- `error` `TEXT`
- `created_at`, `updated_at` `TIMESTAMPTZ NOT NULL`
- Indexes: partial index on non-terminal `status`, descending index on `created_at`
