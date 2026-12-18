# FinSight 2.0 — Architecture Roadmap

This roadmap organizes the platform into six foundational engineering capabilities. Each capability begins with a focused spec and ends with reviewable evidence. All six pillars have been implemented and verified across local benchmarks, security tests, and reproducible Docker/Floci profiles. See [CURRENT_STATE.md](CURRENT_STATE.md) and each capability guide under [docs/guides/](guides/) for implementation details and verification evidence.

## Delivery rules

1. Record the engineering question and baseline before changing behavior.
2. Define the smallest useful scope and acceptance criteria in a module spec.
3. Make one coherent implementation change at a time.
4. Run checks relevant to that change and inspect actual outputs.
5. Record design decisions in an ADR when a choice affects later modules.
6. Publish measured results with dataset/config versions and known limitations.

Do not introduce a technology because it appears in the target architecture. Choose it when a requirement and evidence justify it. Keep a modular monolith initially; run a separate worker only when asynchronous ingestion or job isolation needs it. Kubernetes and autoscaling are optional learning experiments, not release gates.

## Advanced Retrieval Engine

**Learning:** recall, precision, ranking, chunking, metadata filtering, and evaluation.
**Problem:** current search components exist, but ingestion metadata and evaluation do not yet provide a reliable quality baseline.

### Scope

- Audit document ingestion, chunk identity, metadata, and source provenance.
- Create a reviewed dataset of 30–50 questions with expected answer facts, source document/chunk references, entity, form, period, and query category.
- Establish a vector-only baseline and a lexical BM25 baseline.
- Compare hybrid search (RRF) and hybrid plus reranking with identical corpus and judged queries.
- Add metadata-filter, table, exact-number, prose, multi-period, cross-company, and unanswerable cases.
- Add query rewriting/decomposition and parent-child retrieval only as controlled experiments after the baselines.
- Assess table-aware extraction and SEC XBRL facts for numeric questions; keep separate results for structured facts and narrative retrieval.

### Acceptance evidence

- Dataset schema, annotation notes, and source references are committed (no private data/secrets).
- One command runs each configuration against a pinned corpus/index/model setup and saves per-query results.
- Report includes Recall@5, Recall@10, MRR, and NDCG@10; comparisons use the same queries and judged relevant sources.
- Report includes error analysis and retrieval latency; no winner is claimed from aggregate scores alone.
- Evaluation differentiates retrieval metrics from answer/citation metrics.
- Re-ingestion behavior is deterministic and safe for the tested source corpus.

### Tasks

1. Map current ingestion-to-search path and document defects/assumptions.
2. Define corpus and metadata contract; correct missing period and provenance fields.
3. Stabilize chunk/document identifiers and make ingestion repeatable.
4. Finalize evaluation item schema and annotation policy.
5. Build/verify vector and BM25 baselines.
6. Run hybrid/RRF; verify filters are applied consistently to both retrievers.
7. Add reranking experiment and latency capture.
8. Evaluate table extraction and numeric fact strategy.
9. Implement only the best-supported query decomposition/parent-child experiment.
10. Publish benchmark report and Retrieval ADRs.

## Multi-Provider AI Gateway

**Learning:** provider abstraction, routing, streaming, retries, and billing semantics.
**Problem:** model calls should be replaceable and observable without scattering provider-specific code.

### Scope

- Define a narrow provider interface and normalized request/response/stream contracts.
- Add Ollama first, then OpenAI, Anthropic, and Gemini adapters as configured optional providers.
- Add explicit model routing, timeout handling, bounded retries, and fallback policy.
- Track provider/model, request attempt, latency, token usage when available, and cost estimate with a price source/version.
- Support streaming without losing trace/cancellation/error semantics.
- Avoid claiming a timed-out request was not billed; preserve uncertain attempt outcomes.

### Acceptance evidence

- Contract tests run against provider fakes; live smoke tests are opt-in and require credentials.
- Failure-injection scenarios cover safe retry/fallback, uncertain timeout without automatic replay, final outcome, attempts, usage, and elapsed time.
- Streaming and cancellation behavior is demonstrated.
- Provider cost/usage fields distinguish reported usage from estimates and unavailable values.

## Controlled Agent Runtime

**Learning:** workflow state, transitions, permissions, and failure recovery.
**Problem:** research and comparison tasks need explicit, bounded execution rather than opaque free-form agent loops.

### Scope

- Implement a financial research workflow and a filing comparison workflow using explicit typed state and transitions.
- Expose retrieval and deterministic calculator tools through server-authorized capabilities.
- Set call, token, time, retry, and output limits.
- Persist resumable workflow state where needed; include idempotency for retried operations.
- Add human approval only for future consequential/external actions; read-only research requires no artificial approval step.

### Acceptance evidence

- State-transition traces for normal, insufficient-evidence, tool-error, timeout, and limit-exceeded paths.
- Tests prove unauthorized tools cannot be called by manipulating model output.
- Workflow terminates within configured bounds and surfaces partial/failure outcomes clearly.

## Enterprise Backend & Security

**Learning:** authentication, authorization, tenant isolation, quotas, and auditability.
**Problem:** a multi-user service must isolate each organization's content and activity.

### Scope

- Define organization, user, role, API key, document ownership, and audit event models.
- Enforce tenant scope in API authorization and every retrieval/document operation.
- Add quotas and key revocation/rotation; store only hashed API key material.
- Define transactions and deletion/retention behavior.
- Keep deployment and data-retention assumptions explicit.

### Acceptance evidence

- Cross-tenant API, retrieval, citation, and document access tests deny access.
- RBAC matrix covers allowed and denied actions.
- Audit log captures key administrative and research events without secrets.
- Quota and transaction behavior is tested at boundaries.

## AI Observability & Tracing

**Learning:** traces, metrics, latency, usage, and quality monitoring.
**Problem:** failures and quality regressions must be attributable to stages and versions.

### Scope

- Trace request, retrieval stages, reranker, workflow transitions, provider attempts, and citation validation.
- Record stage latency, outcomes, token usage, cost estimate, retries, and retrieval/answer evaluation signals.
- Use OpenTelemetry-compatible instrumentation where practical; redact secrets and avoid retaining raw sensitive prompts by default.
- Build a dashboard and define actionable alert thresholds after baseline measurements.

### Acceptance evidence

- A sample trace can be followed from API request through retrieved evidence and model response.
- Failed requests and fallback attempts are visible with correlation IDs.
- Dashboard values reconcile with a small known test run; data-retention/redaction behavior is documented.

## Production Infrastructure & Cloud IaC

**Learning:** packaging, background jobs, CI/CD, deployment, and load behavior.
**Problem:** a credible service needs repeatable setup, safe operations, and known capacity limits.

### Scope

- Pin dependencies and container images; define local development and deployment profiles.
- Add CI for linting, type/schema checks as adopted, and appropriate unit/integration/security tests.
- Add a queue and Redis only when ingestion/background jobs require asynchronous processing or shared coordination.
- Deploy a small environment with secrets management, health checks, backups, and migrations.
- Load-test representative query and ingestion paths; document bottlenecks.
- Evaluate Kubernetes/autoscaling only if measured operational requirements justify them.

### Acceptance evidence

- Clean setup and deployment instructions are reproducible.
- CI gate and deployment/rollback procedure are documented.
- Load report states workload, machine/deployment profile, latency percentiles, failure rate, and limitations.
- Backup/restore and secret handling are described and exercised for the chosen environment.

## Sequence and gates

| Order | Capability Pillar | Gate to proceed |
|---:|---|---|
| 1 | Advanced Retrieval Engine | Reproducible benchmark, source metadata, and error analysis |
| 2 | Multi-Provider AI Gateway | Provider contract, bounded recovery semantics, and streaming evidence |
| 3 | Controlled Agent Runtime | Bounded workflows and permission/failure tests |
| 4 | Enterprise Backend | Tenant isolation and RBAC evidence |
| 5 | AI Observability | End-to-end traces and reconciled dashboard metrics |
| 6 | Production Infrastructure | Reproducible deployment and measured load/operations report |

The gates establish learning milestones, not a promise that every technology listed will be adopted. Revisit scope if evidence shows a simpler design better meets the requirements.
