# Contract: Background Jobs & RQ Worker (`JOB_BACKEND`)

**Feature Branch**: `codex/module-6-production-infrastructure`  
**Created**: 2026-12-18  

## 1. Environment Configuration

| Variable | Values | Default | Description |
|---|---|---|---|
| `JOB_BACKEND` | `inline` \| `redis` | `inline` | `inline` executes on in-process `ThreadPoolExecutor`s (Module 3 behavior). `redis` enqueues to RQ queues `finsight-agent` and `finsight-eval`. |
| `REDIS_URL` | Redis DSN | `redis://127.0.0.1:6379/0` (when `JOB_BACKEND=redis`) | Connection string for RQ queues and Redis rate limiter. |
| `AGENT_RUN_DATABASE_URL` | Postgres DSN | required when `JOB_BACKEND=redis` | Must point to PostgreSQL when `JOB_BACKEND=redis` because API and `worker` are separate OS processes. |

## 2. Queue & Enqueue Semantics

- **HTTP API Contracts Unchanged**:
  - `POST /api/v1/agent/runs`, `GET /api/v1/agent/runs/{run_id}`, `POST /api/v1/agent/runs/{run_id}/cancel` keep exact Module 3 / Module 5 response schemas and status transitions.
  - `POST /api/v1/evaluation/run` and `GET /api/v1/evaluation/status` keep exact existing response schemas.
- **Queues**:
  - `finsight-agent` — handles bounded financial research and filing comparison `AgentRun` tasks.
  - `finsight-eval` — handles benchmark evaluation tasks.
- **Idempotency & Cancellation**:
  - Duplicate `idempotency_key` submissions within an org return the existing run without enqueuing duplicate work.
  - Cancelled runs transition to `cancelled` in PostgreSQL; the RQ worker checks persisted run cancellation state prior to and during stage execution and stops cleanly without overwriting `cancelled` with `completed`.
- **Observability Correlation**:
  - Every enqueued payload includes `run_id`, `org_id`, `user_id`, and `correlation_id`.
  - Worker execution restores `correlation_id` in telemetry context so spans written by the worker reconcile with the originating HTTP request trace in Module 5.
