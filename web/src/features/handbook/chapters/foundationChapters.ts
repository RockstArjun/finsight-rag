import type { HandbookChapter } from '../handbookData'

export const FOUNDATION_CHAPTERS: HandbookChapter[] = [
  {
    id: 'start-here',
    number: '01',
    badge: 'WELCOME · QUICKSTART',
    readMinutes: 5,
    title: 'Start Here: FinSight Explained From Zero',
    subtitle:
      'New to Retrieval-Augmented Generation (RAG), FastAPI backends, or multi-tenant AI? This opening chapter starts from absolute basics—showing what problem FinSight solves, every port on your machine, and how to run it in three commands.',
    realWorldProblem:
      'If you ask a generic LLM chatbot "What was Apple\'s FY2024 Services gross margin trend vs FY2023?", it either guesses numbers from memory (hallucination) or sends your firm\'s private research memos to an external cloud API. Worse, beginners cloning big AI repos rarely see how vector search, authentication, rate limits, and cloud backups actually fit together.',
    analogy:
      'Think of FinSight like a glass-walled financial research kitchen: instead of hiding the recipe inside one black-box prompt, every station—filing cutter, dual library index, deterministic calculator, security guard, and flight recorder—is visible, documented, and interactive right in your browser.',
    glossary: [
      {
        term: 'RAG (Retrieval-Augmented Generation)',
        meaning:
          'A pattern that searches trusted documents FIRST to collect verified paragraphs and tables, then hands only that evidence to an AI model so it answers from facts instead of guessing.',
      },
      {
        term: 'SEC 10-K / 10-Q Filings',
        meaning:
          'Official annual (10-K) and quarterly (10-Q) financial statements public U.S. companies file with the Securities and Exchange Commission.',
      },
      {
        term: 'Corpus (11,712 Chunks)',
        meaning:
          'Our indexed filing library split cleanly into 6,681 financial table chunks and 5,031 prose chunks across 72 local SEC filings.',
      },
      {
        term: 'Offline Fallback (BM25)',
        meaning:
          'Keyword-based ranking built into the API server itself—if your local AI model server (Ollama) is off, FinSight still retrieves exact filing matches in ~30 ms.',
      },
      {
        term: 'FinSight Obsidian',
        meaning:
          'Our single-source design system in configs/theme.json that keeps React screens, Swagger docs (/docs), and README banners visually identical.',
      },
    ],
    steps: [
      {
        title: 'Clone & Configure Environment',
        detail:
          'Copy .env.example to .env. Leave AUTH_ENABLED=false to explore freely in single-user mode, or set AUTH_ENABLED=true with a 32+ character AUTH_JWT_SECRET to test enterprise login & tenant isolation.',
        artifact: '.env.example',
      },
      {
        title: 'Launch Full Stack With One Command',
        detail:
          'Run `npm run up` from the repo root. It starts Floci (local AWS emulator), runs Terraform for S3/Secrets/RDS/Redis, applies SQL migrations, seeds the 4 starter logins, and launches API, RQ Worker, Qdrant, Jaeger, and React.',
        artifact: 'scripts/stack_up.sh',
      },
      {
        title: 'Explore Without Logging In (You Are Here!)',
        detail:
          'Opening http://localhost:5174 lands directly on this Platform Handbook. Flip through chapters, inspect Mermaid diagrams, copy starter role credentials, and click Sound: ON/OFF anytime.',
        artifact: 'http://localhost:5174/',
      },
      {
        title: 'Jump Into Interactive Labs',
        detail:
          'Visit /retrieval to compare semantic vs keyword vs reranked search live, or toggle Learn Mode: ON in the workspace topbar to reveal plain-English explainers on every screen.',
        artifact: 'http://localhost:5174/retrieval',
      },
    ],
    sections: [
      {
        heading: 'Core Pillars Built Inside This Repository',
        summary:
          'FinSight progresses cleanly from foundational data retrieval all the way to enterprise governance and cloud hardening—each pillar backed by real automated tests and documentation.',
        bullets: [
          {
            label: '1. Evidence-First Hybrid Retrieval & Evaluation',
            detail:
              'Table-safe SEC chunking, Qdrant dense vectors + JSON BM25 alignment, Reciprocal Rank Fusion (RRF), cross-encoder reranking, and reviewed Recall@K / MRR / nDCG benchmarks.',
            files: [
              'src/finsight/ingestion/chunkers.py',
              'src/finsight/retrieval/hybrid_retriever.py',
            ],
          },
          {
            label: '2. Multi-Provider AI Gateway & Grounded Chat',
            detail:
              'One clean adapter interface supporting local Ollama, OpenAI, Anthropic, and Google Gemini with live Server-Sent Events (SSE) token streaming and inline [chunk_id] attribution.',
            files: ['src/finsight/llm/gateway.py', 'src/finsight/llm/providers/ollama.py'],
          },
          {
            label: '3. Controlled Agent Runtime & Deterministic Tools',
            detail:
              'Bounded multi-step research & company comparison workflows where financial growth and margin math execute in Python—never in LLM guesswork—persisted via Idempotency-Key.',
            files: ['src/finsight/runtime/engine.py', 'src/finsight/tools/financial_calculator.py'],
          },
          {
            label: '4. Enterprise Auth, RBAC, Tracing & Cloud IaC',
            detail:
              'JWT + fs_live_ API keys, 16-scope RBAC, tenant-private uploads, daily org quotas, PII-redacted OpenTelemetry tracing into Jaeger, Redis/RQ workers, and Terraform + Floci.',
            files: ['src/finsight/enterprise/service.py', 'infra/terraform/main.tf'],
          },
        ],
      },
      {
        heading: 'Built-In Learning Chrome: Learn Mode, Sound & Creator License',
        summary:
          'Every screen in FinSight was engineered to teach clearly without forcing you to dig through source code first.',
        bullets: [
          {
            label: 'Learn Mode: ON / OFF',
            detail:
              'Found inside the topbar once you enter the workspace. Switching it ON reveals interactive architecture banners, clickable pipeline stage explainers, and direct repo file pointers.',
            files: ['web/src/shared/components/LearnBanner.tsx'],
          },
          {
            label: 'Procedural Web Audio Sound Toggle',
            detail:
              'Uses zero audio files—the browser synthesizes crisp click, toggle, success, and error chimes via Web Audio API oscillators. Mute or unmute anytime using Sound: ON/OFF.',
            files: ['web/src/shared/sound/soundEngine.ts'],
          },
          {
            label: 'Creator Recognition & Educational Non-Commercial License',
            detail:
              'Created by Arjun Chauhan (GitHub @RockstArjun, LinkedIn rockstarjun) strictly for educational study, classroom instruction, and portfolio demonstration. Commercial/SaaS use requires permission.',
            files: ['LICENSE', 'NOTICE'],
          },
        ],
      },
    ],
    comparisonTable: {
      caption: 'Complete Port & Live Service Directory (When Running `npm run up`)',
      columns: ['Service', 'URL / Port', 'Purpose & Auth Requirement'],
      rows: [
        [
          'Platform Handbook (Default)',
          'http://localhost:5174/',
          'Interactive book UI, diagrams & starter logins (No login needed)',
        ],
        [
          'Retrieval Lab Route',
          'http://localhost:5174/retrieval',
          '4-mode search, Compare A vs B & Corpus Explorer',
        ],
        [
          'Workspace Sign-In Route',
          'http://localhost:5174/login',
          'JWT login form when AUTH_ENABLED=true',
        ],
        [
          'Branded Swagger UI',
          'http://localhost:8001/docs',
          'Interactive OpenAPI 3.1 API console with Authorize modal',
        ],
        [
          '3-Column ReDoc Reference',
          'http://localhost:8001/redoc',
          'Grouped REST & SSE endpoint documentation',
        ],
        [
          'Live Theme Workbook',
          'http://localhost:8001/docs/theme',
          'Color swatches, typography & CSS token spec from theme.json',
        ],
        [
          'Qdrant Vector Dashboard',
          'http://localhost:6333/dashboard',
          'Inspect 11,712 embedded vector points & payload metadata',
        ],
        [
          'Jaeger Trace Waterfall',
          'http://localhost:16686',
          'Inspect live OTLP spans exported by FastAPI & RQ worker',
        ],
        [
          'Floci AWS Emulator',
          'http://localhost:4566/_floci/health',
          'Local S3, Secrets Manager, RDS Postgres (:7001) & Redis (:6380)',
        ],
        [
          'Host Ollama (Optional)',
          'http://localhost:11434',
          'Local bge-m3 embeddings & gemma LLM chat (run `ollama serve`)',
        ],
      ],
    },
    workedExample: {
      title: 'Quickstart Verification In Your Terminal',
      explanation:
        'After cloning and running `npm run up`, verify both the API health telemetry (including automatic demo account seeding) and frontend routes in two seconds:',
      snippet: `cp .env.example .env
# Optional: enable login gate in .env with AUTH_ENABLED=true & AUTH_JWT_SECRET=<32+ chars>
npm run up

# Verify API, Postgres tables, Redis rate limits, and auto-seeded demo logins:
curl -s http://127.0.0.1:8001/api/v1/health | python3 -m json.tool
# -> "status": "ok", "corpus_count": 11712, "demo_accounts_seeded": true`,
    },
    tryIt: {
      title: 'Your First 3-Minute Tour',
      actions: [
        'Keep the sticky left chapter rail open and try typing "BM25" or "JWT" into SEARCH HANDBOOK.',
        'Toggle Sound: ON / OFF in the top header to hear the synthesized Web Audio chime.',
        'Click "02. Auto-Seeded Demo Accounts & RBAC Roles" next to see the 4 starter accounts already waiting in PostgreSQL.',
      ],
    },
    takeaways: [
      'Opening http://localhost:5174 lands directly on this Platform Handbook with zero login friction.',
      'Dedicated routes (/retrieval, /evaluation, /gateway, /agents, /observability, /admin, /login) map 1:1 to sidebar items.',
      'BM25 sparse retrieval always stays available offline even when host Ollama is turned off.',
    ],
  },
  {
    id: 'demo-accounts-rbac',
    number: '02',
    badge: 'AUTH · STARTER ROLES',
    readMinutes: 6,
    title: 'Auto-Seeded Demo Accounts, JWT & RBAC',
    subtitle:
      'Learn how FinSight proves who you are (Authentication), checks what you are allowed to touch (RBAC Authorization), isolates companies cleanly, and auto-seeds 4 test logins in PostgreSQL on startup.',
    realWorldProblem:
      'When beginners clone an auth-enabled repository, they hit a blank login wall and have to hunt through SQL scripts to create a user. Worse, developers often confuse Authentication (401) with Authorization (403), or store plain-text passwords in database tables.',
    analogy:
      'Authentication is the airport security gate checking your passport (issuing a short-lived signed boarding pass = JWT). Authorization (RBAC) is checking whether your ticket lets you walk into Economy (viewer), Business Lounge (analyst), or Air Traffic Control (admin). Startup auto-seeding prints four practice boarding passes right onto your desk—and shuts off automatically in production.',
    glossary: [
      {
        term: 'PBKDF2-HMAC-SHA256 (310,000 rounds)',
        meaning:
          'Slow cryptographic one-way password hashing with a random 16-byte salt per user. Even someone reading the PostgreSQL users table cannot recover AdminPass123!.',
      },
      {
        term: 'HS256 JWT Bearer Token',
        meaning:
          'A signed JSON token (Header.Payload.Signature) containing user_id, org_id, role, and expiration (iat/exp). FinSight verifies its HMAC signature on every API call without querying passwords again.',
      },
      {
        term: 'RBAC (Role-Based Access Control)',
        meaning:
          'Mapping each of the 3 roles (viewer, analyst, admin) to an exact allowlist of 16 permission scopes such as retrieval:read, gateway:chat, and admin:keys.',
      },
      {
        term: 'Idempotent Auto-Seeding',
        meaning:
          'An operation safe to run 100 times: FastAPI inserts missing starter orgs/users once on startup (`bootstrap_enterprise_on_startup()`), and never overwrites passwords you changed later.',
      },
      {
        term: 'Cross-Tenant 404 Masking',
        meaning:
          "When Partner (Northstar) asks for an Agent Run or Trace belonging to Acme, FinSight returns 404 Not Found—never even confirming that Acme's ID exists.",
      },
    ],
    steps: [
      {
        title: 'API Lifespan Boot Seeds Starter Tenants',
        detail:
          'When FastAPI boots outside production (`FINSIGHT_ENV != production`), `bootstrap_enterprise_on_startup()` checks PostgreSQL and inserts missing acme (admin, analyst, viewer) and northstar (partner) accounts cleanly.',
        artifact: 'src/finsight/enterprise/bootstrap.py',
      },
      {
        title: 'User Signs In -> Receives Signed JWT',
        detail:
          'Submitting email + password to POST /api/v1/auth/login verifies PBKDF2-SHA256 in constant time (`hmac.compare_digest`) and returns an HS256 JWT plus Principal metadata.',
        artifact: 'POST /api/v1/auth/login',
      },
      {
        title: 'Protected Route Resolves Principal + Permission',
        detail:
          'On every request, `get_current_principal()` reads Authorization: Bearer <jwt> OR X-API-Key: fs_live_..., then `require_permission("...")` checks ROLE_PERMISSIONS[role].',
        artifact: 'src/finsight/api/auth.py',
      },
      {
        title: 'Tenant Isolation & Audit Log Execute Server-Side',
        detail:
          'All retrieval filters, private docs, quotas, agent runs, and telemetry queries filter strictly by `principal.org_id`, recording sanitized events to `audit_events`.',
        artifact: 'src/finsight/enterprise/service.py',
      },
    ],
    includesCredentials: true,
    sections: [
      {
        heading: 'How FastAPI Protects Both Local Dev & Multi-Tenant Mode',
        summary:
          'One environment switch (`AUTH_ENABLED=true|false`) toggles cleanly between zero-friction local study and strict enterprise security—without ever weakening tenant isolation when enabled.',
        bullets: [
          {
            label: 'AUTH_ENABLED=false (Instant Local Mode)',
            detail:
              'FastAPI assigns an in-memory `local_dev_principal()` (`org_id="__local__"`, `role="admin"`) unless you explicitly send a Bearer or X-API-Key header for testing.',
            files: ['src/finsight/api/auth.py'],
          },
          {
            label: 'AUTH_ENABLED=true (Fail-Closed Enterprise Mode)',
            detail:
              'Requires a >=32-character AUTH_JWT_SECRET and reachable PostgreSQL. Missing tokens return HTTP 401; unreachable Postgres fails closed with HTTP 503 rather than falling back to memory.',
            files: ['src/finsight/api/main.py', 'src/finsight/enterprise/postgres_store.py'],
          },
          {
            label: 'Production Guardrail (`FINSIGHT_ENV=production`)',
            detail:
              'Starter demo user auto-seeding disables itself automatically whenever FINSIGHT_ENV is production/prod (unless overridden via FINSIGHT_AUTO_SEED_DEMO_USERS=true).',
            files: ['src/finsight/enterprise/bootstrap.py', '.env.example'],
          },
        ],
      },
    ],
    comparisonTable: {
      caption: 'Understanding Every HTTP Security & Quota Response Code in FinSight',
      columns: ['Status', 'Meaning', 'When FinSight Returns It'],
      rows: [
        [
          '401 Unauthorized',
          'Who are you?',
          'Missing/malformed header, wrong password, expired JWT, or revoked fs_live_ API key',
        ],
        [
          '403 Forbidden',
          'Known user, wrong role',
          'Authenticated viewer tries POST /gateway/chat/stream (needs analyst) or POST /admin/keys (needs admin)',
        ],
        [
          '404 Not Found',
          'Missing or other tenant',
          'Northstar Partner tries to read/cancel an Acme Agent Run or trace (prevents ID enumeration)',
        ],
        [
          '429 Too Many Requests',
          'Slow down / daily cap hit',
          'Caller exceeded per-minute rate limit OR organization exceeded daily_retrieval/chat/agent_run limit',
        ],
        [
          '503 Unavailable',
          'Fail-closed dependency down',
          'AUTH_ENABLED=true while Postgres/Secrets cannot be reached, or Dense embeddings called while Ollama is off',
        ],
      ],
    },
    workedExample: {
      title: 'Inspecting Login -> Authenticated Search via curl',
      explanation:
        'Try logging in from terminal as `analyst@acme.com`, capture the temporary JWT into a variable, and inspect your active principal via `/auth/me`:',
      snippet: `# 1. Exchange starter credentials for a signed HS256 JWT:
TOKEN=$(curl -s -X POST http://127.0.0.1:8001/api/v1/auth/login \\
  -H "Content-Type: application/json" \\
  -d '{"email":"analyst@acme.com","password":"AnalystPass123!"}' \\
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 2. Verify active principal, org_id, and role:
curl -s http://127.0.0.1:8001/api/v1/auth/me -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
# -> {"principal": {"org_slug": "acme", "org_name": "Acme Capital", "role": "analyst", "auth_type": "jwt"}}`,
    },
    tryIt: {
      title: 'Try RBAC & Cross-Tenant Isolation Live',
      actions: [
        'Click "Use this role -> Sign In" on viewer@acme.com above, navigate to AI research chat, and confirm the server rejects streaming chat with HTTP 403.',
        'Sign out, sign back in as admin@acme.com, upload a short private note in Workspace Admin -> Private Documents.',
        "Sign out and sign in as partner@northstar.com: search for your note title in Retrieval Lab and confirm Acme's private note is completely invisible to Northstar!",
      ],
    },
    takeaways: [
      '4 starter users across 2 organizations (`acme` + `northstar`) auto-seed cleanly outside production.',
      'Passwords are salted + hashed with 310,000 PBKDF2-SHA256 iterations; API keys store only SHA-256 digests + 8-char prefix.',
      "Cross-tenant access returns HTTP 404 (not 403) so attackers cannot probe whether another company's ID exists.",
    ],
  },
  {
    id: 'architecture-diagrams',
    number: '03',
    badge: 'ARCHITECTURE · MERMAID',
    readMinutes: 5,
    title: 'System Architecture & Live Diagrams',
    subtitle:
      'See the entire platform on one blueprint: why FinSight uses a clean Modular Monolith + optional Redis worker, how 11 tables live happily inside one PostgreSQL database, and trace a single user request hop by hop.',
    realWorldProblem:
      'Many tutorials jump straight into 12 separate microservices—making local setup brittle, debugging impossible for beginners, and spreading simple database transactions across distributed queues unnecessarily.',
    analogy:
      'FinSight uses a well-organized skyscraper approach (Modular Monolith): one shared building with strict keycard floors (Retrieval, Gateway, Agents, Enterprise, Observability), a single unified vault (`finsight` database), and a heavy freight elevator (`finsight-worker`) that runs separately only when CPU-heavy evaluation jobs need isolation.',
    glossary: [
      {
        term: 'Modular Monolith',
        meaning:
          'Keeping cohesive domain packages cleanly separated inside one FastAPI process so local development needs zero service mesh—while keeping interfaces narrow enough to split later if traffic demands.',
      },
      {
        term: 'Single Postgres Database (`finsight`)',
        meaning:
          'Every relational table lives in one PostgreSQL database (`finsight`), initialized safely by forward-only SHA-256 checksummed migrations (`schema_migrations`). Integration tests isolate via table prefixes instead of creating extra databases.',
      },
      {
        term: 'Nginx SSE Reverse Proxy',
        meaning:
          'In Docker, port 5174 serves static React bundles AND forwards `/api/*` to FastAPI `:8000` with `proxy_buffering off` so streamed AI tokens appear word-by-word immediately.',
      },
      {
        term: 'X-Correlation-ID',
        meaning:
          'A unique trace stamp attached to every HTTP request by FastAPI middleware and copied into error payloads, telemetry spans, and Jaeger waterfalls so any failure can be found in seconds.',
      },
    ],
    steps: [
      {
        title: 'Browser Hits Nginx (:5174)',
        detail:
          'Static React assets load immediately (with Mermaid diagrams split into lazy async chunks). API calls proxy transparently under `/api/v1/*` with zero CORS headaches.',
        artifact: 'web/nginx.conf',
      },
      {
        title: 'FastAPI Middleware Stamps & Guards Request',
        detail:
          'Assigns `X-Correlation-ID`, enforces per-minute rate limits (`memory` or `redis`), validates JWT/API key, checks RBAC permission, and enforces daily org quota.',
        artifact: 'src/finsight/api/main.py',
      },
      {
        title: 'Services Coordinate Storage & Providers',
        detail:
          'Retrieval hits Qdrant (`:6333`) + in-memory BM25 JSON (`11,712` chunks); State writes commit to Postgres (`finsight`); AI prompts route through the Gateway (`Ollama` default or cloud SDKs).',
        artifact: 'src/finsight/api/services.py',
      },
      {
        title: 'Telemetry & Background Jobs Complete',
        detail:
          'TraceRecorder scrubs PII, checks `[ID chunk_id]` citations, persists spans to Postgres, and emits best-effort OTLP batches to OTel Collector (`:4318`) -> Jaeger (`:16686`).',
        artifact: 'src/finsight/observability/context.py',
      },
    ],
    diagramIds: [
      'platformOverview',
      'retrievalPipeline',
      'securityRbac',
      'agentStateMachine',
      'observabilityFlow',
    ],
    sections: [
      {
        heading: 'Every Database Table Inside PostgreSQL (`finsight`)',
        summary:
          'Whether running against local Postgres `:5432` or Floci RDS `:7001`, `scripts/migrate.py up` executes `0001_baseline.sql` under an advisory lock to initialize all 11 tables idempotently.',
        bullets: [
          {
            label: 'Enterprise & Governance (6 tables)',
            detail:
              'organizations (quotas + retention policy), users (salted PBKDF2 hashes + role), api_keys (SHA-256 prefix/hash + expiry/revoked), documents (private upload metadata), quota_usage (UTC daily counters), audit_events (sanitized security trail).',
            files: ['src/finsight/enterprise/postgres_store.py'],
          },
          {
            label: 'Agents, Telemetry & Migrations (5 tables)',
            detail:
              'agent_runs (durable workflow JSON state + Idempotency-Key), telemetry_traces, telemetry_spans, telemetry_alert_rules (SLA thresholds per org), and schema_migrations (applied SQL checksums).',
            files: ['src/finsight/migrations/sql/0001_baseline.sql'],
          },
        ],
      },
    ],
    comparisonTable: {
      caption: 'Storage & Runtime Responsibilities Across FinSight Services',
      columns: ['Component', 'Primary Store / Engine', 'Failure Mode (Designed Fail-Safe)'],
      rows: [
        [
          'Vector Search',
          'Qdrant v1.18.2 (1024-dim bge-m3)',
          'Returns HTTP 503 actionable Ollama/BM25 guidance; BM25 stays online',
        ],
        [
          'Lexical Search',
          'Versioned JSON BM25 Snapshot',
          'Protected by RLock; aligned 1:1 with Qdrant IDs via snapshot_id hash',
        ],
        [
          'Auth, Quotas & Audit',
          'PostgreSQL (finsight DB)',
          'Fail-closed HTTP 503 when AUTH_ENABLED=true and DB is unreachable',
        ],
        [
          'Queue & Rate Limit',
          'Redis / Floci Valkey (:6380)',
          'Falls back cleanly to inline ThreadPoolExecutor & local memory when configured',
        ],
        [
          'Tracing Export',
          'OTel Collector -> Jaeger',
          'Best-effort HTTP push with short timeout; never crashes user API requests',
        ],
      ],
    },
    workedExample: {
      title: 'Inspect Live Nginx -> FastAPI SSE Proxy Configuration',
      explanation:
        'Notice why Server-Sent Events (streaming chat) never stutter in Docker: `proxy_buffering off` and `proxy_read_timeout 300s` in `web/nginx.conf` flush every token chunk immediately.',
      snippet: `location /api/ {
    proxy_pass http://api:8000;
    proxy_http_version 1.1;
    proxy_buffering off;       # Critical for real-time SSE token deltas
    proxy_cache off;
    proxy_read_timeout 300s;   # Allows multi-step local Ollama synthesis
}`,
    },
    tryIt: {
      title: 'Explore Any Diagram Below Like an Architect',
      actions: [
        'Click "Mermaid source" on any of the 5 diagrams above to read the exact Mermaid syntax generating the chart.',
        'Click "Copy Mermaid" to paste an architecture diagram directly into your own GitHub README or Obsidian notes.',
        'Check Jaeger at http://localhost:16686 after running a search or login to watch real traces land.',
      ],
    },
    takeaways: [
      'A Modular Monolith keeps debugging simple while maintaining strict clean boundaries between domains.',
      'All 11 relational tables share one `finsight` database—zero duplicate databases to juggle in DBeaver.',
      'Diagrams in this page lazy-load via dynamic `import("mermaid")` + SVG caching so initial load has zero lag.',
    ],
  },
  {
    id: 'project-folder-map',
    number: '04',
    badge: 'CODEBASE · STUDY PLAN',
    readMinutes: 5,
    title: 'Interactive Project Folder Map & Study Plan',
    subtitle:
      'Cloned or forked the repo and wondering where to read first? Explore every folder interactively by category and follow our guided 5-Day Study Plan from bottom layer to UI.',
    realWorldProblem:
      'Opening an unfamiliar codebase with dozens of Python packages, React features, Terraform files, and shell scripts feels overwhelming when nobody tells you which files are core contracts versus thin wrappers.',
    analogy:
      'Rather than reading a novel starting on page 400 (`routes.py`), this chapter hands you a color-coded museum floor map plus a 5-day self-paced tour starting at the data schemas and ending at cloud Terraform.',
    glossary: [
      {
        term: 'Contract-First (`schemas.py`)',
        meaning:
          'Pydantic v2 models defining exact inputs, outputs, field bounds (`top_k <= 20`), and Swagger examples before a single endpoint executes.',
      },
      {
        term: 'Adapter / Repository Boundary',
        meaning:
          'A tiny Python `Protocol` or base class separating business logic (`Service`) from real databases (`PostgresEnterpriseRepository`) or offline unit-test fakes (`InMemoryEnterpriseRepository`).',
      },
      {
        term: 'Feature-Sliced React (`web/src/features/`)',
        meaning:
          'Organizing frontend components, custom lessons, and colocated Vitest tests by product capability (`retrieval`, `handbook`, `evaluation`, `observability`, `admin`) rather than dumping 40 files in one components folder.',
      },
    ],
    steps: [
      {
        title: 'Day 1: Read Invariants & Contracts',
        detail:
          'Open `.specify/memory/constitution.md`, `configs/theme.json`, and `src/finsight/api/schemas.py` to learn the non-negotiable guarantees and API payloads.',
        artifact: 'src/finsight/api/schemas.py',
      },
      {
        title: 'Day 2: Follow Evidence Ingestion -> Hybrid Retrieval',
        detail:
          'Trace `ingestion/chunkers.py` -> `indexing/bm25_index.py` + `vectorstore.py` -> `retrieval/hybrid_retriever.py` -> `evaluation/metrics.py`.',
        artifact: 'src/finsight/retrieval/',
      },
      {
        title: 'Day 3: Master Gateway Streaming & Bounded Agents',
        detail:
          'Read `llm/gateway.py` (retry/fallback rules), `tools/financial_calculator.py`, and `runtime/engine.py` (state machine + Idempotency-Key).',
        artifact: 'src/finsight/runtime/engine.py',
      },
      {
        title: 'Day 4–5: Security, Tracing, IaC & React Workbench',
        detail:
          'Walk `enterprise/bootstrap.py` & `service.py`, `observability/citation_validator.py`, `infra/terraform/`, `scripts/stack_up.sh`, and `web/src/features/`.',
        artifact: 'infra/terraform/',
      },
    ],
    includesProjectMap: true,
    sections: [
      {
        heading: 'Clean Separation Between Routes, Services & Stores',
        summary:
          'Notice how every backend package avoids circular imports and keeps unit testing fast (~28 seconds for all 227 tests with zero Docker or Ollama needed).',
        bullets: [
          {
            label: 'FastAPI Transport (`src/finsight/api/`)',
            detail:
              'Validates JSON inputs, extracts JWT/API keys, enforces rate limits & RBAC scopes, and converts domain exceptions into clean HTTP 401/403/404/429/503 responses.',
            files: ['src/finsight/api/routes.py', 'src/finsight/api/main.py'],
          },
          {
            label: 'Offline Unit Tests + Live Integration Tests (`tests/`)',
            detail:
              'Unit & security suites (`tests/unit/`, `tests/security/`) run anywhere offline using in-memory fakes; opt-in Postgres integration suites live cleanly under `tests/integration/`.',
            files: ['tests/unit/test_enterprise_bootstrap.py', 'tests/security/'],
          },
        ],
      },
    ],
    comparisonTable: {
      caption: '5-Day Beginner-Friendly Codebase Walkthrough Schedule',
      columns: ['Day', 'Focus Pillar', 'Top 3 Files to Open First'],
      rows: [
        [
          'Day 1',
          'Rules, Contracts & Theme',
          'AGENTS.md · .specify/memory/constitution.md · configs/theme.json',
        ],
        [
          'Day 2',
          'Chunking, Retrieval & Eval',
          'ingestion/chunkers.py · retrieval/hybrid_retriever.py · evaluation/metrics.py',
        ],
        [
          'Day 3',
          'LLM Gateway & Bounded Agents',
          'llm/gateway.py · runtime/engine.py · tools/financial_calculator.py',
        ],
        [
          'Day 4',
          'Security, RBAC & Observability',
          'enterprise/bootstrap.py · enterprise/security.py · observability/citation_validator.py',
        ],
        [
          'Day 5',
          'Cloud Infra, UI & Spec Kit',
          'migrations/runner.py · scripts/stack_up.sh · web/src/features/retrieval/RetrievalPage.tsx',
        ],
      ],
    },
    workedExample: {
      title: "Running Only One Pillar's Tests While Learning",
      explanation:
        'When studying a specific folder, run just its unit tests in under 2 seconds before running the full suite:',
      snippet: `# Study startup auto-seeding + OpenAPI contract:
PYTHONPATH=src .venv/bin/pytest -q tests/unit/test_enterprise_bootstrap.py tests/unit/test_openapi_docs.py

# Study chunkers, BM25, RRF fusion, and retrieval filters:
PYTHONPATH=src .venv/bin/pytest -q tests/unit/test_chunkers.py tests/unit/test_hybrid_retriever.py

# Study React Handbook & App routing in < 3s:
cd web && npx vitest run src/features/handbook/HandbookPage.test.tsx src/app/App.test.tsx`,
    },
    tryIt: {
      title: 'Explore Folders Interactive Inspector',
      actions: [
        'Use the category filter chips (`Backend`, `Frontend`, `Spec Kit`, `Infra & Ops`, `Tests & Docs`) above.',
        'Click any directory row on the left to inspect its exact key entry files and the architectural pattern it demonstrates.',
      ],
    },
    takeaways: [
      'Every directory in `src/finsight/` maps to one clear engineering responsibility.',
      'Unit and security tests run 100% offline in seconds so learners can experiment safely.',
      'Spec Kit folders (`specs/001` through `009`) let you trace every feature chronologically.',
    ],
  },
]
