import type { HandbookChapter } from '../handbookData'

export const ENTERPRISE_AND_INFRA_CHAPTERS: HandbookChapter[] = [
  {
    id: 'agent-runtime',
    number: '08',
    badge: 'AGENTS · STATE MACHINE',
    readMinutes: 6,
    title: 'Controlled Agent Runtime & Deterministic Tools',
    subtitle:
      'Discover why unconstrained AI agent loops fail in institutional finance, how FinSight enforces explicit state transitions, hard budget bounds, Idempotency-Key deduplication, and Python math calculators.',
    realWorldProblem:
      'Letting an LLM write free-form tool calls in an open `while True` loop causes three classic production disasters: infinite API loops burning money, silent arithmetic hallucinations (e.g., wrong YoY % growth), and duplicate runs when a user double-clicks Submit.',
    analogy:
      'Imagine replacing a rogue freelancer who has your blank checkbook with an audited checklist robot: it has a strict timer, max 12 steps, max 4 companies, an exact Python calculator it MUST use for math, and a flight recorder in PostgreSQL so crashes never lose history.',
    glossary: [
      {
        term: 'Server Tool Allowlist',
        meaning:
          'Models CANNOT invent tool names or shell commands. Server policy restricts runs exclusively to `retrieve_evidence`, `calculate_growth_rate`, `calculate_margin`, and `citation_formatter`.',
      },
      {
        term: 'Idempotency-Key',
        meaning:
          'Required request header (`Idempotency-Key: <uuid>`) stored uniquely per `(org_id, idempotency_key)` in PostgreSQL. Replaying the exact request returns the original run cleanly; reusing the same key with DIFFERENT parameters is rejected.',
      },
      {
        term: 'Abstention on Empty Evidence',
        meaning:
          'If retrieval finds zero grounded passages across the requested filing scopes, the agent completes cleanly with an explicit insufficient-evidence message WITHOUT calling any generation LLM.',
      },
      {
        term: 'Cooperative Cancellation',
        meaning:
          'POST /api/v1/agents/runs/{run_id}/cancel flags cancellation across `queued`, `running`, `retrieving`, and even synchronous `synthesizing` helper threads (checked every 0.1s).',
      },
    ],
    steps: [
      {
        title: 'Validate Request Bounds & Idempotency-Key',
        detail:
          'FastAPI validates `workflow` (`research` or `comparison`), max 4 ticker scopes, `top_k <= 8`, `max_steps <= 12`, and `deadline_seconds <= 300`, checking `(org_id, Idempotency-Key)` in `agent_runs`.',
        artifact: 'POST /api/v1/agents/runs',
      },
      {
        title: 'Execute Per-Ticker Scoped Retrieval (`retrieving`)',
        detail:
          'Comparison workflows query each issuer scope separately so Apple passages never crowd out Microsoft passages, aborting safely if any required scope errors.',
        artifact: 'src/finsight/runtime/engine.py',
      },
      {
        title: 'Compute Audited Python Math (`calculate_*`)',
        detail:
          'Requested growth rates and profit margins execute inside deterministic pure-Python calculators returning exact Decimal/rounded results + formula inputs.',
        artifact: 'src/finsight/tools/financial_calculator.py',
      },
      {
        title: 'Synthesize or Abstain + Persist (`completed`)',
        detail:
          'If evidence is present, AI Gateway drafts an answer grounded in retrieved chunks and calculations; terminal state, steps, calculations, and sources persist cleanly per tenant in Postgres.',
        artifact: 'src/finsight/runtime/postgres_store.py',
      },
    ],
    diagramIds: ['agentStateMachine'],
    sections: [
      {
        heading: 'Crash Recovery & Multi-Worker Offloading',
        summary:
          'Whether running inline during local dev or asynchronously inside the `finsight-worker` RQ container, run integrity holds cleanly across restarts.',
        bullets: [
          {
            label: 'Crash Recovery (`INTERRUPTED_ERROR`)',
            detail:
              'When `PostgresRunRepository` boots after a process crash, any non-terminal runs (`queued`, `running`, `retrieving`, `synthesizing`) left stranded from the dead PID are automatically transitioned to `failed` (`INTERRUPTED_ERROR`).',
            files: ['src/finsight/runtime/postgres_store.py'],
          },
          {
            label: 'Optional Async Worker Pool (`JOB_BACKEND=redis`)',
            detail:
              "Setting JOB_BACKEND=redis detaches submitted runs from API memory (`finsight-agent` queue) while honoring Postgres cancellations (`AND status != 'cancelled'`).",
            files: ['src/finsight/jobs/queue.py', 'src/finsight/jobs/tasks.py'],
          },
          {
            label: 'Interactive Agent Runtime Lab (`/agents`)',
            detail:
              'Step through 4 real agent workflows on a clickable state machine diagram (`_ALLOWED_TRANSITIONS`), test `calculate_growth_rate`/`calculate_margin`, and probe server `ALLOWED_TOOLS` enforcement.',
            files: [
              'web/src/features/agent-runtime/AgentRuntimePage.tsx',
              'web/src/features/agent-runtime/agentSim.ts',
            ],
          },
        ],
      },
    ],
    comparisonTable: {
      caption: 'Enforced Safety Guardrails Inside Controlled Agent Runtime',
      columns: ['Guardrail', 'Hard Ceiling', 'Why It Exists'],
      rows: [
        [
          'Company Scopes',
          '<= 4 entities per run',
          'Prevents combinatorial fan-out and guarantees balanced cross-company interleaving',
        ],
        [
          'Passages Per Scope',
          '<= 8 chunks (UI default: 5)',
          'Keeps LLM context sharp and free from noisy diluted snippets',
        ],
        ['Max Reasoning Steps', '<= 12 steps (UI default: 8)', 'Eliminates runaway agent loops'],
        [
          'Wall-Clock Deadline',
          '<= 300s (UI default: 120s)',
          'Caps compute cost and releases server resources predictably',
        ],
        [
          'Tool Allowlist',
          '4 read-only / math tools',
          'Zero arbitrary code execution, file deletion, or external HTTP side effects',
        ],
      ],
    },
    workedExample: {
      title: 'Deterministic Tool Trace + State Transitions (Company Comparison)',
      explanation:
        'Notice how `calculate_growth_rate` and `calculate_margin` produce exact numeric provenance BEFORE synthesis begins:',
      snippet: `{
  "status": "completed",
  "workflow": "comparison",
  "trace": [
    {"step": 1, "state": "queued",       "detail": "Accepted with Idempotency-Key=cmp-2026-01"},
    {"step": 2, "state": "retrieving",   "detail": "Fetched AAPL (5 chunks) & MSFT (5 chunks)"},
    {"step": 3, "state": "calculating",  "tool": "calculate_margin", "inputs": {"profit": 180683, "revenue": 391035}, "result": 46.2063},
    {"step": 4, "state": "synthesizing", "detail": "Generated comparison referencing [ID ...]; 2 calculations verified"},
    {"step": 5, "state": "completed",    "detail": "Persisted to agent_runs scoped to org_id=acme"}
  ]
}`,
    },
    tryIt: {
      title: 'Explore the Controlled Agent Learning Lab (`/agents`)',
      actions: [
        'Step through `State Machine Replay` (`Research + Math`, `Zero-Evidence Abstention`, `Cooperative Cancel`) and click state nodes to inspect legal `_ALLOWED_TRANSITIONS`.',
        'Switch to `Calculator & Tool Allowlist` to verify deterministic Python math and confirm unauthorized calls like `run_shell` trigger `PermissionError`.',
        'Apply a Guided Workflow Preset in Section `01` when signed in to launch a real bounded run and watch the live state diagram trace every phase.',
      ],
    },
    takeaways: [
      'Financial math is 100% deterministic Python—never delegated to token prediction.',
      'Idempotency-Key prevents duplicate agent runs and double token spend on retries.',
      'Cross-tenant isolation applies everywhere: Northstar cannot read or cancel Acme runs.',
    ],
  },
  {
    id: 'enterprise-observability',
    number: '09',
    badge: 'SECURITY · OBSERVABILITY',
    readMinutes: 7,
    title: 'Enterprise Governance, Multi-Tenancy & Tracing',
    subtitle:
      'Go behind the scenes of multi-tenant data isolation, zero-downtime API key rotation, rate limiting vs daily quotas, PII redaction, deterministic citation validation, and live Jaeger trace waterfalls.',
    realWorldProblem:
      'In real multi-user AI platforms, two subtle bugs cause severe incidents: forgetting tenant filters inside a vector index leaks confidential M&A notes to rival orgs, while logging raw user prompts leaks passwords/PII straight into observability dashboards.',
    analogy:
      'Enterprise Governance acts like a bank vault + tamper-proof ledger (isolated safety deposit boxes per tenant + zero-downtime key swaps). Observability acts like a privacy-safe aircraft black box—recording exact millisecond timings, costs, and citation grades while permanently blacking out personal names, tokens, and filing text.',
    glossary: [
      {
        term: 'Atomic Key Rotation',
        meaning:
          'Revoking an old `fs_live_` API key and issuing a brand-new replacement inside ONE database transaction—zero downtime gap or orphaned partial state.',
      },
      {
        term: 'Tenant Visibility Filter',
        meaning:
          'Qdrant uses `IsEmptyCondition("tenant_id")` OR `MatchValue("tenant_id", org_id)`. BM25 filters via `visibility_matches()`, sharing public SEC chunks globally while isolating private chunks strictly.',
      },
      {
        term: 'Rate Limit vs Daily Quota',
        meaning:
          'Rate Limit (`RATE_LIMIT_PER_MINUTE=60` in Redis) blocks sudden 60-second bursts. Daily Quota (`quota_usage` in Postgres) caps total daily consumption (`500` searches, `100` chats, `50` runs/day per org).',
      },
      {
        term: 'PII Redaction & Query Fingerprint',
        meaning:
          '`sanitize_telemetry_attributes` strips tokens, emails, passwords, DSNs, and raw queries, replacing query identity with only a 12-char non-reversible SHA-256 hash + character length.',
      },
      {
        term: 'Citation Validator (`validate_citations`)',
        meaning:
          'Deterministic post-generation parser checking every `[ID chunk_id]` marker in an AI answer against actually retrieved chunks, computing exact `citation_coverage` (`0.0..1.0`).',
      },
    ],
    steps: [
      {
        title: 'Authenticate Caller & Enforce Sliding Rate Limit + Org Quota',
        detail:
          'Verify JWT or `X-API-Key` SHA-256 digest, check fixed 60s Redis window (`finsight:rl:{org}:{actor}:{window}`), then increment UTC daily quota cleanly before invoking costly LLMs.',
        artifact: 'src/finsight/api/rate_limit.py',
      },
      {
        title: 'Record Nested TraceRecorder Spans',
        detail:
          'Each operation records child spans (`retrieval`, `rerank`, `provider`, `tool`, `citation`) tagged cleanly with `X-Correlation-ID`.',
        artifact: 'src/finsight/observability/context.py',
      },
      {
        title: 'Scrub PII & Verify Inline Citations',
        detail:
          'Attribute sanitizer wipes raw credentials/emails/prompts, while `validate_citations()` flags any invented `[ID ...]` references before writing telemetry.',
        artifact: 'src/finsight/observability/redaction.py',
      },
      {
        title: 'Evaluate SLA Alerts & Export to Jaeger',
        detail:
          '`ObservabilityService` evaluates P95 latency, error rate, and citation coverage against per-org thresholds (`telemetry_alert_rules`) while pushing OTLP JSON spans to Jaeger (`:16686`).',
        artifact: 'src/finsight/observability/service.py',
      },
    ],
    diagramIds: ['securityRbac', 'observabilityFlow'],
    sections: [
      {
        heading: 'Zero-Secret Guarantees Across Both Audit & Telemetry Logs',
        summary:
          "Even if a developer accidentally passes a `password` or `dsn` field inside internal metadata maps, FinSight's defensive sanitizers drop it cleanly before saving.",
        bullets: [
          {
            label: 'Immutable Security Audit Log (`audit_events`)',
            detail:
              'Logs every login success/denial, key create/rotate/revoke, private doc upload/delete, quota change, and retention purge—admin-readable at GET /api/v1/admin/audit.',
            files: ['src/finsight/enterprise/security.py'],
          },
          {
            label: 'One-Click OTLP JSON Download (`/otlp`) & Gantt Waterfall',
            detail:
              'Every trace in Observability (`/observability`) supports inspecting child span timings visually on a Gantt waterfall chart OR exporting standards-compliant OTLP JSON, plus an offline Citation Validator & PII Redaction sandbox.',
            files: [
              'web/src/features/observability/ObservabilityPage.tsx',
              'web/src/features/observability/observabilitySim.ts',
            ],
          },
          {
            label: 'Interactive RBAC & Multi-Tenant Lab (`/admin`)',
            detail:
              'Even in local mode (`AUTH_ENABLED=false`), Workspace Admin (`/admin`) lets learners test all 16 RBAC scopes per role, simulate Qdrant/BM25 cross-tenant blocking between `acme` and `northstar`, and trace SHA-256 key rotation.',
            files: [
              'web/src/features/admin/AdminPage.tsx',
              'web/src/features/admin/enterpriseSim.ts',
            ],
          },
        ],
      },
    ],
    comparisonTable: {
      caption: 'Burst Protection vs. Daily Usage Governance',
      columns: [
        'Control Mechanism',
        'Backing Store',
        'Scope / Window',
        'Response Headers / Behavior',
      ],
      rows: [
        [
          'Anonymous Login Limiter',
          'Redis or Memory',
          'IP / 60s window',
          'HTTP 429 + Retry-After + X-RateLimit-Remaining: 0',
        ],
        [
          'Authenticated API Rate Limit',
          'Redis (`RATE_LIMIT_BACKEND=redis`)',
          'org + actor / 60s',
          'HTTP 429; `/api/v1/health` intentionally exempt for monitoring',
        ],
        [
          'Organization Daily Quotas',
          'PostgreSQL (`quota_usage`)',
          'org_id / UTC date',
          'Tracks `retrieval`, `chat`, `agent_run` (`500` / `100` / `50` defaults)',
        ],
        [
          'SLA Alert Thresholds',
          'PostgreSQL (`telemetry_alert_rules`)',
          'Configurable window',
          'Flags warning/critical alerts for latency, error rate & low citation coverage',
        ],
      ],
    },
    workedExample: {
      title: 'Before & After PII Redaction + Citation Coverage Check',
      explanation:
        'See how FinSight protects privacy in `telemetry_spans` while verifying grounded citations deterministically:',
      snippet: `# 1. PII & Secret Redaction (redaction.py):
Raw input:    {"query": "Email ceo@acme.com token=Bearer abc123secret", "dsn": "postgres://..."}
Saved span:   {"query_fingerprint": "9f86d081884c", "query_length": 44}  # Secret + raw query stripped!

# 2. Citation Coverage Check (citation_validator.py):
Retrieved IDs: {"chunk-a1", "chunk-b2"}
LLM Answer:    "Revenue rose 12% [ID chunk-a1], and guidance [ID hallucinated-99]..."
Saved result:  valid_citation_count=1, invalid_citation_count=1, citation_coverage=0.5`,
    },
    tryIt: {
      title: 'Explore Both the Observability & Enterprise Security Labs',
      actions: [
        'On `/observability` (signed in as `analyst@acme.com` or `admin@acme.com`), test `Hallucinated ID Injected` in the Citation Validator Sandbox, inspect stripped secret keys in PII Redaction, and click any bar in the Gantt Span Waterfall.',
        'On `/admin` (works both in local mode and signed in as `admin@acme.com`), toggle `Viewer`, `Analyst`, and `Admin` inside the RBAC Permission Tester (`5/16` -> `10/16` -> `16/16` scopes) and switch `Acme Capital` vs `Northstar Research` in the Tenant Isolation Demo.',
        'Open Jaeger UI at http://localhost:16686 (`finsight-api`) to compare FinSight’s Trace Waterfall side-by-side with full OTLP span exports!',
      ],
    },
    takeaways: [
      'Private chunks and shared SEC chunks co-exist safely inside one Qdrant collection and BM25 index.',
      'Rate limits (60s bursts in Redis) and daily quotas (UTC counters in Postgres) complement each other cleanly.',
      'Observability never sacrifices tenant privacy: prompts, emails, tokens, and DSNs are scrubbed before storage.',
    ],
  },
  {
    id: 'infra-spec-theme',
    number: '10',
    badge: 'DEVOPS · SPEC KIT · THEME',
    readMinutes: 8,
    title: 'Production Infra, Obsidian Theme & Spec Kit Playbook',
    subtitle:
      'Master the complete engineering toolchain that makes FinSight reproducible anywhere: GitHub Spec Kit "vibe coding with discipline", supply-chain CVE hardening, Redis workers, Floci + Terraform AWS emulation, k6 load benchmarks, and single-source Obsidian theming.',
    realWorldProblem:
      'AI-coded side projects usually collapse after a few features because prompts overwrite earlier assumptions, packages harbor CVEs, React CSS drifts away from backend Swagger, and nobody can recreate the database cleanly from scratch.',
    analogy:
      'Think of Spec Kit + Infrastructure Hardening as aerospace blueprints plus pre-flight automated inspections: every new wing begins as a written specification checked against unbreakable Constitution rules, builds inside pinned SHA-256 containers with 0 CVEs, and launches via one repeatable command (`npm run up`).',
    glossary: [
      {
        term: 'GitHub Spec Kit (`specs/001`..`012`)',
        meaning:
          'Structured AI development workflow: `Constitution` (rules) -> `Specify` (user stories) -> `Plan` & `Research` (architecture) -> `Data Model & Contracts` -> `Tasks` (checklist) -> `Implement + Verify`.',
      },
      {
        term: 'uv Universal Lockfiles',
        meaning:
          '`requirements.lock` and `requirements-api.lock` pin exact Python hashes, using CPU-only PyTorch (`+cpu`) inside Docker to eliminate gigabytes of unused CUDA wheels.',
      },
      {
        term: 'Advisory-Locked Migrations (`0001_baseline.sql`)',
        meaning:
          '`MigrationRunner` acquires `pg_advisory_lock` so two API replicas starting simultaneously never race, verifies SHA-256 SQL checksums, and records versions in `schema_migrations`.',
      },
      {
        term: 'Floci Local AWS Emulator',
        meaning:
          'Runs local AWS-compatible S3 buckets, Secrets Manager (`finsight/app`), RDS PostgreSQL (`:7001`), and Valkey Redis (`:6380`) on `:4566` so Terraform IaC runs 100% free on your laptop.',
      },
      {
        term: 'FinSight Obsidian (`configs/theme.json`)',
        meaning:
          'Single canonical JSON palette synced automatically by `scripts/sync_theme.py` to React (`tokens.css`), Favicon SVGs, README hero banners, and FastAPI Swagger/ReDoc HTML.',
      },
    ],
    steps: [
      {
        title: 'Write Constitution & Spec Before Coding (`specs/00N-*`)',
        detail:
          'Define plain-English P1..Pn user scenarios (`spec.md`), architecture tradeoffs (`plan.md`), schemas (`data-model.md`), and step checklist (`tasks.md`) before touching source files.',
        artifact: '.specify/memory/constitution.md',
      },
      {
        title: 'Follow Mandatory Git Discipline (`AGENTS.md`)',
        detail:
          'Branch cleanly as `feat/<slug>` or `fix/<slug>` from updated `main`, write Conventional Commits (`feat(scope): imperative`), update this Handbook + `docs/LEARNING_NOTEBOOK.md`, and keep zero `Module N` labels in user-facing UI.',
        artifact: 'AGENTS.md',
      },
      {
        title: 'Run Full Supply-Chain, Coverage & Theme Gates',
        detail:
          'GitHub Actions verifies `ruff` (0 errors), `pytest --cov-branch >= 75%`, `pip-audit`, Trivy image/filesystem CVE scans (`0` HIGH/CRITICAL), Prettier, Vitest coverage (`>= 75/75/65/60`), `tsc`, and Oxlint.',
        artifact: '.github/workflows/ci.yml',
      },
      {
        title: 'Ship Reproducibly via Terraform, Floci & Safe Backups',
        detail:
          '`npm run up` provisions Floci resources via Terraform, runs migrations, seeds demo logins, and boots health-checked containers; `npm run down` tears down cleanly and reclaims Docker cache.',
        artifact: 'infra/terraform/main.tf',
      },
    ],
    sections: [
      {
        heading: 'How to "Vibe Code" Production Software Using This Repo\'s Playbook',
        summary:
          'You can inspect every chronological design step inside `specs/` (`001` through `009`) to see exactly how FinSight evolved safely without breaking existing capabilities.',
        bullets: [
          {
            label: 'Why `AGENTS.md` + `Constitution` Prevent AI Drift',
            detail:
              'Every future AI session reads `AGENTS.md` and `.specify/memory/constitution.md` (`v1.1.0`) automatically—preserving single-DB `finsight`, offline unit testability, Arjun Chauhan attribution, sound mute toggles, and `--no-deps` Docker rebuild safety.',
            files: ['AGENTS.md', 'CONTRIBUTING.md', 'docs/LEARNING_NOTEBOOK.md'],
          },
          {
            label: 'S3 pg_dump Backup & Restore Parity Verified',
            detail:
              '`ops/backup/s3_backup.py` compresses Postgres dumps, verifies SHA-256 checksums, uploads to Floci/AWS S3, and restores cleanly with exact row-count parity across all 11 tables.',
            files: ['ops/backup/s3_backup.py', 'docs/runbooks/backup-restore.md'],
          },
        ],
      },
    ],
    comparisonTable: {
      caption: 'Measured `k6 v0.57.0` Load Benchmarks (Apple M2, 8 Cores, 16 GiB RAM)',
      columns: [
        'Scenario (`loadtest/k6/`)',
        'Workload',
        'Error Rate',
        'Median / p95 Latency',
        'Throughput / Outcome',
      ],
      rows: [
        [
          'health.js',
          '10 VUs · 15s (8,216 reqs)',
          '0.00%',
          '17.11 ms / 25.15 ms',
          '547.56 req/s (Passed SLA)',
        ],
        [
          'retrieval.js',
          '2->6 VUs · 25s (403 reqs)',
          '0.00%',
          '105.62 ms / 167.63 ms',
          '15.96 req/s (Passed SLA)',
        ],
        [
          'agent_run.js',
          '2 VUs x 2 iters (4 runs)',
          '0.00%',
          '38.32 s / 46.05 s e2e',
          '4/4 completed deterministically',
        ],
        [
          'chat_optional.js',
          '1 VU x 2 iters (Ollama 12b)',
          '50% (cold >60s)',
          '31.48 s warm response',
          'Bound by local LLM generation speed',
        ],
      ],
    },
    workedExample: {
      title: 'Full Local Verification Checklist Before Opening Any Pull Request',
      explanation:
        'Run these exact backend, theme, shell, security audit, and frontend quality gates—every check executes completely offline:',
      snippet: `# 1. Backend lint, theme sync, shell check & branch coverage (>=75%):
PYTHONPATH=src .venv/bin/python scripts/sync_theme.py --check
bash -n scripts/stack_up.sh scripts/stack_down.sh
make test-coverage

# 2. Frontend audit, formatting, coverage, types, lint & production bundle:
cd web
npm audit --audit-level=high
npm run format:check && npm run test:coverage && npm run typecheck && npm run lint && npm run build`,
    },
    tryIt: {
      title: 'Test Single-Source Theme Sync & Live Docs Workbook',
      actions: [
        'Open http://localhost:8001/docs/theme to inspect live Obsidian color swatches, radii, and HTTP pills served directly from `configs/theme.json`.',
        'Open http://localhost:8001/docs to compare how backend Swagger UI shares the exact same obsidian styling and fonts as this React Handbook.',
        'Read `specs/009-public-platform-handbook/spec.md` in your editor to see how this very Handbook feature was designed before coding!',
      ],
    },
    takeaways: [
      'Spec-driven AI development (`Constitution` -> `Spec` -> `Plan` -> `Tasks`) keeps complex apps maintainable.',
      'Pinned lockfiles, non-root containers, and zero HIGH/CRITICAL CVEs protect every build.',
      'One `configs/theme.json` file keeps React, Swagger UI, ReDoc, and docs banners 100% synchronized.',
    ],
  },
]
