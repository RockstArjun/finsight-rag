import { FOUNDATION_CHAPTERS } from './chapters/foundationChapters'
import { RAG_AND_AI_CHAPTERS } from './chapters/ragAndAiChapters'
import { ENTERPRISE_AND_INFRA_CHAPTERS } from './chapters/enterpriseAndInfraChapters'

export type StarterAccountCard = {
  id: string
  orgSlug: string
  orgName: string
  role: 'admin' | 'analyst' | 'viewer'
  email: string
  password: string
  headline: string
  canDo: string[]
  cannotDo: string[]
}

export type RbacPermissionRow = {
  scope: string
  category: 'Retrieval & Eval' | 'AI & Agents' | 'Observability' | 'Admin & Security'
  description: string
  viewer: boolean
  analyst: boolean
  admin: boolean
}

export type HandbookDiagram = {
  id: string
  title: string
  subtitle: string
  code: string
  walkthrough: string[]
}

export type ProjectFolderCategory =
  | 'All'
  | 'Backend'
  | 'Frontend'
  | 'Spec Kit'
  | 'Infra & Ops'
  | 'Tests & Docs'

export type ProjectFolderNode = {
  path: string
  category: Exclude<ProjectFolderCategory, 'All'>
  purpose: string
  keyFiles: string[]
  patternTaught: string
}

export type HandbookSectionBlock = {
  heading: string
  summary: string
  bullets: { label: string; detail: string; files?: string[] }[]
}

export type HandbookGlossaryTerm = {
  term: string
  meaning: string
}

export type HandbookStep = {
  title: string
  detail: string
  artifact?: string
}

export type HandbookComparisonTable = {
  caption: string
  columns: string[]
  rows: string[][]
}

export type HandbookWorkedExample = {
  title: string
  explanation: string
  snippet: string
}

export type HandbookTryIt = {
  title: string
  actions: string[]
}

export type HandbookChapter = {
  id: string
  number: string
  badge: string
  readMinutes: number
  title: string
  subtitle: string
  realWorldProblem: string
  analogy: string
  glossary: HandbookGlossaryTerm[]
  steps: HandbookStep[]
  sections: HandbookSectionBlock[]
  diagramIds?: string[]
  includesCredentials?: boolean
  includesProjectMap?: boolean
  comparisonTable?: HandbookComparisonTable
  workedExample: HandbookWorkedExample
  tryIt: HandbookTryIt
  takeaways: string[]
}

export const CREATOR_RECOGNITION = {
  name: 'Arjun Chauhan',
  role: 'Creator & Architect — FinSight Research Platform',
  githubUrl: 'https://github.com/RockstArjun',
  repoUrl: 'https://github.com/RockstArjun/finsight-rag',
  linkedinUrl: 'https://www.linkedin.com/in/rockstarjun/',
  licenseTitle: 'FinSight Educational & Non-Commercial Software License',
  licenseSummary:
    'Free to fork, run locally, inspect, and teach for learning and non-commercial study with attribution preserved. Commercial deployment, SaaS hosting, or paid deliverables require permission from Arjun Chauhan.',
}

export const STARTER_ACCOUNTS: StarterAccountCard[] = [
  {
    id: 'acme-admin',
    orgSlug: 'acme',
    orgName: 'Acme Capital',
    role: 'admin',
    email: 'admin@acme.com',
    password: 'AdminPass123!',
    headline: 'Full Organization Administrator (Acme Capital)',
    canDo: [
      'Create, rotate, and revoke scoped fs_live_ API keys',
      'Upload and delete tenant-private filings & update daily quotas',
      'Edit Observability SLA alert thresholds, purge retention data, and audit all events',
      'Execute all retrieval, evaluation, research chat, and agent workflows',
    ],
    cannotDo: [
      'Cannot view or delete private documents, agent runs, or traces belonging to Northstar Research',
    ],
  },
  {
    id: 'acme-analyst',
    orgSlug: 'acme',
    orgName: 'Acme Capital',
    role: 'analyst',
    email: 'analyst@acme.com',
    password: 'AnalystPass123!',
    headline: 'Research Analyst (Acme Capital)',
    canDo: [
      'Run Dense, BM25, Hybrid, and Reranked searches across public SEC + Acme private docs',
      'Stream AI Research Chat answers (SSE) with inline [chunk_id] verification',
      'Launch and cancel multi-step Agent Runtime comparisons & grade evaluation qrels',
      'Upload private Acme documents and inspect Acme telemetry waterfalls',
    ],
    cannotDo: [
      'HTTP 403 Forbidden on API keys, quota limits, document delete, threshold edits, and audit logs',
    ],
  },
  {
    id: 'acme-viewer',
    orgSlug: 'acme',
    orgName: 'Acme Capital',
    role: 'viewer',
    email: 'viewer@acme.com',
    password: 'ViewerPass123!',
    headline: 'Read-Only Portfolio Observer (Acme Capital)',
    canDo: [
      'Browse the Retrieval Lab and inspect Corpus Explorer chunks',
      'Read Evaluation benchmark metrics, provider catalogs, and completed agent run outputs',
      'View listed private documents belonging to Acme Capital',
    ],
    cannotDo: [
      'HTTP 403 Forbidden on SSE chat synthesis, launching agent runs, uploads, or admin routes',
    ],
  },
  {
    id: 'northstar-partner',
    orgSlug: 'northstar',
    orgName: 'Northstar Research',
    role: 'analyst',
    email: 'partner@northstar.com',
    password: 'NorthstarPass123!',
    headline: 'Isolated Second-Tenant Analyst (Northstar Research)',
    canDo: [
      'Access the shared 11,712-chunk public SEC filing corpus seamlessly',
      'Run isolated private uploads, agent runs, and observability traces inside Northstar only',
      'Test real fail-closed cross-tenant boundaries against Acme Capital',
    ],
    cannotDo: [
      'Never sees Acme private filings, Acme API keys, or Acme agent runs (API returns HTTP 404)',
    ],
  },
]

export const RBAC_PERMISSION_MATRIX: RbacPermissionRow[] = [
  {
    scope: 'retrieval:read',
    category: 'Retrieval & Eval',
    description:
      'Search public SEC filings and owning tenant private chunks + explore corpus stats',
    viewer: true,
    analyst: true,
    admin: true,
  },
  {
    scope: 'evaluation:read',
    category: 'Retrieval & Eval',
    description: 'View benchmark queries, metrics (Recall@K, MRR, nDCG), and job progress',
    viewer: true,
    analyst: true,
    admin: true,
  },
  {
    scope: 'evaluation:write',
    category: 'Retrieval & Eval',
    description: 'Save human relevance judgments (0-3) and trigger 4-mode benchmark jobs',
    viewer: false,
    analyst: true,
    admin: true,
  },
  {
    scope: 'documents:read',
    category: 'Admin & Security',
    description: 'List private filings indexed for the caller organization',
    viewer: true,
    analyst: true,
    admin: true,
  },
  {
    scope: 'documents:write',
    category: 'Admin & Security',
    description: 'Upload and chunk private tenant documents into Qdrant + BM25',
    viewer: false,
    analyst: true,
    admin: true,
  },
  {
    scope: 'documents:delete',
    category: 'Admin & Security',
    description: 'Delete private documents and purge their vectors/BM25 entries atomically',
    viewer: false,
    analyst: false,
    admin: true,
  },
  {
    scope: 'gateway:read',
    category: 'AI & Agents',
    description:
      'Inspect enabled AI providers (Ollama, OpenAI, Anthropic, Gemini) and model pricing',
    viewer: true,
    analyst: true,
    admin: true,
  },
  {
    scope: 'gateway:chat',
    category: 'AI & Agents',
    description: 'Stream grounded SSE answers with verified inline filing citations',
    viewer: false,
    analyst: true,
    admin: true,
  },
  {
    scope: 'agents:read',
    category: 'AI & Agents',
    description: 'Inspect durable agent run status, step trace, and tool calculations',
    viewer: true,
    analyst: true,
    admin: true,
  },
  {
    scope: 'agents:write',
    category: 'AI & Agents',
    description: 'Launch and cancel idempotent financial research and comparison runs',
    viewer: false,
    analyst: true,
    admin: true,
  },
  {
    scope: 'observability:read',
    category: 'Observability',
    description: 'Inspect SLA summary, latency bars, OTLP traces, and active citation alerts',
    viewer: false,
    analyst: true,
    admin: true,
  },
  {
    scope: 'observability:manage',
    category: 'Observability',
    description: 'Update org SLA alert thresholds and purge expired telemetry spans',
    viewer: false,
    analyst: false,
    admin: true,
  },
  {
    scope: 'admin:keys',
    category: 'Admin & Security',
    description: 'Provision, rotate atomically, and revoke SHA-256 hashed fs_live_ API keys',
    viewer: false,
    analyst: false,
    admin: true,
  },
  {
    scope: 'admin:quotas',
    category: 'Admin & Security',
    description: 'Read and adjust daily retrieval, chat, and agent-run organization limits',
    viewer: false,
    analyst: false,
    admin: true,
  },
  {
    scope: 'admin:runs_purge',
    category: 'Admin & Security',
    description: 'Purge aged agent runs according to organization retention policy',
    viewer: false,
    analyst: false,
    admin: true,
  },
  {
    scope: 'admin:audit',
    category: 'Admin & Security',
    description: 'Inspect redacted immutable security and governance audit trail events',
    viewer: false,
    analyst: false,
    admin: true,
  },
]

export const HANDBOOK_DIAGRAMS: Record<string, HandbookDiagram> = {
  platformOverview: {
    id: 'platformOverview',
    title: 'End-to-End Platform Architecture',
    subtitle:
      'How a user request flows from React 19 through FastAPI security middleware, Hybrid Retrieval, AI Gateway, Postgres/Redis, and OpenTelemetry.',
    code: `flowchart LR
  User["Analyst / Beginner<br/>React 19 UI (:5174)"] -->|Nginx Proxy| API["FastAPI Monolith (:8001)<br/>Correlation ID · Rate Limit · Auth"]
  API --> Ret["Hybrid Retriever + Reranker<br/>Qdrant Vectors + JSON BM25"]
  API --> GW["Multi-Provider AI Gateway<br/>Ollama · OpenAI · Anthropic · Gemini"]
  API --> Ag["Controlled Agent Runtime<br/>Bounded Steps + Python Math Tools"]
  API --> DB[("PostgreSQL (finsight)<br/>11 Tables + schema_migrations")]
  API --> Redis[("Redis Queue & Limiter<br/>RQ Background Worker")]
  API --> OTel["OTel Collector (:4318) -> Jaeger (:16686)"]`,
    walkthrough: [
      'Every browser call enters Nginx (:5174), which proxies /api requests with SSE buffering disabled so streaming tokens render live.',
      'FastAPI assigns an X-Correlation-ID, checks rate limits (memory or Redis), and verifies JWT/API-Key credentials when AUTH_ENABLED=true.',
      'A single PostgreSQL database named finsight stores tenant users, keys, private doc metadata, agent runs, quotas, audit logs, and telemetry spans.',
    ],
  },
  retrievalPipeline: {
    id: 'retrievalPipeline',
    title: '4-Mode Hybrid Retrieval & Reranking Flow',
    subtitle:
      'Why separating financial tables from prose and fusing Dense vectors + BM25 lexical matching beats naive single-mode vector search.',
    code: `flowchart TD
  Q["User Question + Filters<br/>ticker, form, fiscal_year"] --> Extract["Entity Extractor & Safe Filter Stripper<br/>Removes client tenant_id spoofing"]
  Extract --> Dense["Dense Vector Search<br/>Qdrant (bge-m3 1024-dim)"]
  Extract --> Sparse["Lexical Search (100% Offline)<br/>Safe JSON BM25 Snapshot"]
  Dense --> RRF["Reciprocal Rank Fusion (RRF)<br/>Balances meaning + exact tickers"]
  Sparse --> RRF
  RRF --> Rerank["Cross-Encoder Reranker (Optional)<br/>BAAI/bge-reranker-v2-m3"]
  Rerank --> Context["Parent-Child Context Expansion<br/>Adjacent SEC filing chunks"]`,
    walkthrough: [
      'Client requests can never inject reserved tenant_id or visibility keys — strip_reserved_filters removes them server-side.',
      'If host Ollama is stopped, BM25 sparse search continues working 100% offline in milliseconds over the exact same 11,712 chunk IDs.',
      'Cross-encoder reranking reads query + candidate pairs jointly to lift MRR to 0.7857 on the reviewed 13-query benchmark.',
    ],
  },
  securityRbac: {
    id: 'securityRbac',
    title: 'Authentication, Auto-Seeding, RBAC & Tenant Isolation',
    subtitle:
      'Fail-closed multi-tenancy from startup PostgreSQL bootstrap down to Qdrant/BM25 visibility filters.',
    code: `flowchart LR
  Boot["FastAPI Lifespan Boot<br/>dev: auto-seed acme + northstar"] --> PG[("organizations + users")]
  Req["API Request"] --> Cred{"AUTH_ENABLED?"}
  Cred -->|false| Local["Local Dev Principal<br/>org_id=__local__"]
  Cred -->|true| Check["Verify HS256 JWT or<br/>SHA-256 X-API-Key"]
  Check --> RBAC["16-Scope RBAC Check<br/>viewer / analyst / admin"]
  RBAC --> Quota["Daily Org Quota + Rate Limit<br/>HTTP 429 on breach"]
  Quota --> Scope["Tenant Visibility Filter<br/>Public SEC OR org private docs"]`,
    walkthrough: [
      'When cloned and booted outside production, FastAPI automatically seeds 4 accounts across acme and northstar without overwriting custom passwords.',
      'Public SEC filings (empty tenant_id) stay readable across organizations, whereas private uploads carry visibility=private and tenant_id=<org_id>.',
      'Every permission check and audit write strips raw passwords, JWT secrets, keys, and database URLs before persistence.',
    ],
  },
  agentStateMachine: {
    id: 'agentStateMachine',
    title: 'Controlled Agent Runtime State Machine',
    subtitle:
      'Explicit transitions, server-owned tool allowlists, Idempotency-Key deduplication, and safe cooperative cancellation.',
    code: `stateDiagram-v2
  [*] --> queued: POST /agents/runs + Idempotency-Key
  queued --> running: Worker / Inline Executor picks up
  running --> retrieving: Execute per-ticker retrieval scopes
  retrieving --> synthesizing: Allowlisted Python math + Evidence ready
  retrieving --> completed: Empty evidence -> Abstain safely
  synthesizing --> completed: Validated prose + source list
  queued --> cancelled: POST /cancel
  running --> cancelled: Cooperative stop check
  retrieving --> cancelled: Abort remaining scopes
  synthesizing --> cancelled: Discard late synthesis
  running --> failed: Budget / deadline / provider error`,
    walkthrough: [
      'Models never invent or invoke arbitrary tools: only retrieve_evidence, calculate_growth_rate, and calculate_margin exist on the server allowlist.',
      'Sending the same Idempotency-Key with identical inputs returns the existing run instead of double-billing LLM calls.',
      'On startup against PostgreSQL, interrupted non-terminal runs from a prior crash are safely transitioned to failed (INTERRUPTED_ERROR).',
    ],
  },
  observabilityFlow: {
    id: 'observabilityFlow',
    title: 'Observability, Citation Verification & Infrastructure Delivery',
    subtitle:
      'End-to-end span tracing with PII redaction, deterministic [chunk_id] checks, Jaeger export, and Terraform + Floci provisioning.',
    code: `flowchart LR
  Trace["TraceRecorder + X-Correlation-ID"] --> Redact["PII & Secret Redaction<br/>Query SHA-256 Fingerprint"]
  Redact --> Cite["Citation Validator<br/>Matches [ID chunk_id] vs Context"]
  Cite --> DB[("PostgreSQL Telemetry<br/>traces + spans + alert_rules")]
  Trace -.->|Best-Effort HTTP| OTel["OTel Collector (:4318)"] --> Jaeger["Jaeger Waterfall UI (:16686)"]
  TF["infra/terraform (Floci/AWS)"] --> Sec["Secrets Manager (finsight/app)"]
  TF --> S3["S3 Backups (pg_dump SHA-256)"]
  TF --> RDS["RDS Postgres (:7001) + Redis (:6380)"]`,
    walkthrough: [
      'Citation validation runs deterministically in Python after LLM streaming completes so users see exact citation coverage percentages.',
      'PII/Secret redaction scrubs bearer tokens, passwords, emails, and raw prompts before spans ever touch PostgreSQL or Jaeger.',
      'The exact same Terraform definitions provision either local Floci resources or real AWS services by toggling var.aws_endpoint_url.',
    ],
  },
}

export const PROJECT_FOLDER_MAP: ProjectFolderNode[] = [
  {
    path: 'src/finsight/api/',
    category: 'Backend',
    purpose:
      'FastAPI routes, Pydantic v2 contracts, OpenAPI Obsidian Swagger/ReDoc UI, auth deps, rate limiter & lifespan boot.',
    keyFiles: [
      'main.py',
      'routes.py',
      'schemas.py',
      'services.py',
      'auth.py',
      'openapi.py',
      'theme.py',
      'rate_limit.py',
    ],
    patternTaught:
      'Thin HTTP transport layer keeping domain logic separate from web serialization.',
  },
  {
    path: 'src/finsight/ingestion/',
    category: 'Backend',
    purpose:
      'SEC HTML/XBRL loaders paired with ProseChunker (tiktoken-bounded) and TableChunker (preserves column headers).',
    keyFiles: ['loaders.py', 'chunkers.py', 'pipeline.py'],
    patternTaught:
      'Deterministic SHA-256 chunk IDs and section-aware table vs narrative splitting.',
  },
  {
    path: 'src/finsight/indexing/',
    category: 'Backend',
    purpose:
      'Qdrant vector store client (bge-m3 1024-dim) and safe zero-pickle JSON BM25 lexical index with snapshot alignment.',
    keyFiles: ['embeddings.py', 'vectorstore.py', 'bm25_index.py'],
    patternTaught: 'Symmetric dense + sparse corpus verification via immutable snapshot_id hashes.',
  },
  {
    path: 'src/finsight/retrieval/',
    category: 'Backend',
    purpose:
      'Hybrid Reciprocal Rank Fusion (RRF), cross-encoder reranking, entity extraction, and fail-closed tenant filter guards.',
    keyFiles: ['hybrid_retriever.py', 'reranker.py', 'entity_extraction.py', 'filters.py'],
    patternTaught:
      'Combining vector + lexical ranks safely without trusting client-supplied filter keys.',
  },
  {
    path: 'src/finsight/evaluation/',
    category: 'Backend',
    purpose:
      'Recall@5/10, MRR, NDCG@10 metric calculators, benchmark runner, and human relevance qrel grading storage.',
    keyFiles: ['metrics.py', 'dataset.py', 'runner.py', 'review.py'],
    patternTaught: 'Measurement-driven RAG iteration with reviewed vs draft judgment separation.',
  },
  {
    path: 'src/finsight/llm/',
    category: 'Backend',
    purpose:
      'Provider-agnostic gateway supporting Ollama, OpenAI, Anthropic, and Gemini with SSE streaming, retries & YAML pricing.',
    keyFiles: ['gateway.py', 'config.py', 'pricing.py', 'types.py', 'providers/ollama.py'],
    patternTaught:
      'Swap local or cloud LLM vendors behind narrow interfaces with explicit cost provenance.',
  },
  {
    path: 'src/finsight/runtime/ & tools/',
    category: 'Backend',
    purpose:
      'Bounded financial research & comparison agent state machine, PostgreSQL durability, and deterministic math calculators.',
    keyFiles: [
      'runtime/engine.py',
      'runtime/postgres_store.py',
      'tools/financial_calculator.py',
      'tools/citation_formatter.py',
    ],
    patternTaught:
      'Server-enforced tool allowlists, Idempotency-Key deduplication, and cooperative cancellation.',
  },
  {
    path: 'src/finsight/enterprise/',
    category: 'Backend',
    purpose:
      'PBKDF2 auth, HS256 JWT, SHA-256 fs_live_ API keys, 16-scope RBAC matrix, org quotas, audit log, and startup starter seeder.',
    keyFiles: [
      'bootstrap.py',
      'security.py',
      'service.py',
      'postgres_store.py',
      'chunking.py',
      'models.py',
    ],
    patternTaught:
      'Fail-closed multi-tenancy inside one PostgreSQL database plus idempotent dev onboarding.',
  },
  {
    path: 'src/finsight/observability/',
    category: 'Backend',
    purpose:
      'Correlation ID contextvars, OTLP TraceRecorder, PII redaction, regex citation validator, and SLA alert rule engine.',
    keyFiles: [
      'context.py',
      'service.py',
      'citation_validator.py',
      'redaction.py',
      'postgres_store.py',
    ],
    patternTaught:
      'Attributing AI latency, provider fallbacks, cost, and citation grounding without logging secrets.',
  },
  {
    path: 'src/finsight/migrations/, jobs/ & config/',
    category: 'Backend',
    purpose:
      'Advisory-locked SQL migrations, Redis/RQ background workers with inline fallback, and Secrets Manager bootstrap loader.',
    keyFiles: [
      'migrations/runner.py',
      'migrations/sql/0001_baseline.sql',
      'jobs/queue.py',
      'config/secrets.py',
    ],
    patternTaught:
      'Clean scale-out path from single-process dev mode to Redis workers and cloud secret stores.',
  },
  {
    path: 'web/src/features/handbook/',
    category: 'Frontend',
    purpose:
      'Public, unauthenticated interactive book UI featuring Mermaid diagrams, glossaries, Project Folder Map, and copy/login demo roles.',
    keyFiles: [
      'HandbookPage.tsx',
      'handbookData.ts',
      'chapters/',
      'components/MermaidDiagram.tsx',
      'components/RoleCredentialsSection.tsx',
    ],
    patternTaught:
      'Code-split rich educational UI accessible by default at / in FinSight Obsidian theme.',
  },
  {
    path: 'web/src/features/retrieval/ & shared/',
    category: 'Frontend',
    purpose:
      'React 19 workbench tabs, global Learn Mode context, Procedural Web Audio SoundProvider, and typed fetch/SSE API client.',
    keyFiles: [
      'retrieval/RetrievalPage.tsx',
      'retrieval/components/CompareView.tsx',
      'shared/sound/soundEngine.ts',
      'shared/learn/learnContext.tsx',
      'shared/api/client.ts',
    ],
    patternTaught:
      '60fps GPU-composited Framer Motion UI with zero-dependency Web Audio feedback and BM25 fallback.',
  },
  {
    path: 'web/src/features/evaluation/',
    category: 'Frontend',
    purpose:
      'Interactive Evaluation Learning Lab featuring an offline Metric Playground (Recall@5, MRR, nDCG@5), guided 0–3 grading rubric, 4-mode Benchmark Visualizer, and Claim/Numeric Faithfulness Sandbox.',
    keyFiles: [
      'EvaluationPage.tsx',
      'metricsMath.ts',
      'faithfulnessSim.ts',
      'components/MetricPlayground.tsx',
      'components/GradingRubricCard.tsx',
      'components/BenchmarkVisualizer.tsx',
      'components/FaithfulnessSandbox.tsx',
    ],
    patternTaught:
      'Offline 1:1 TypeScript metric & numeric faithfulness parity, GPU-composited comparison bars, and live draft qrel preview.',
  },
  {
    path: 'web/src/features/ai-gateway/',
    category: 'Frontend',
    purpose:
      'AI Gateway Learning Lab with offline failover & double-billing guard simulator, YAML token cost estimator, SSE frame timeline inspector, and grounded citation audit.',
    keyFiles: [
      'AiGatewayPage.tsx',
      'gatewaySim.ts',
      'components/GatewayLabSandbox.tsx',
      'components/SseStreamTimeline.tsx',
      'components/GroundedAnswerView.tsx',
    ],
    patternTaught:
      'Retry/timeout billing safety, real-time SSE wire transparency, and citation audit linking.',
  },
  {
    path: 'web/src/features/agent-runtime/',
    category: 'Frontend',
    purpose:
      'Controlled Agent Learning Lab featuring a clickable state machine visualizer, 4-scenario step replay, Python math parity calculators, and ALLOWED_TOOLS policy tester.',
    keyFiles: [
      'AgentRuntimePage.tsx',
      'agentSim.ts',
      'components/StateMachineVisualizer.tsx',
      'components/AgentWalkthroughSandbox.tsx',
    ],
    patternTaught:
      'Bounded finite-state execution, deterministic arithmetic separation, and server tool allowlisting.',
  },
  {
    path: 'web/src/features/observability/',
    category: 'Frontend',
    purpose:
      'AI Observability Learning Lab with offline Citation Validator (`citation_validator.py`), PII & Secret Redaction diff (`redaction.py`), and Gantt Span Waterfall inspector.',
    keyFiles: [
      'ObservabilityPage.tsx',
      'observabilitySim.ts',
      'components/ObservabilityLabSandbox.tsx',
      'components/SpanWaterfallChart.tsx',
    ],
    patternTaught:
      'Deterministic hallucination auditing, zero-secret telemetry sanitization, and OTel Gantt waterfall visibility.',
  },
  {
    path: 'web/src/features/admin/',
    category: 'Frontend',
    purpose:
      'Enterprise Governance & Security Lab featuring a 16-scope RBAC tester, cross-tenant Qdrant/BM25 boundary demo, SHA-256 key rotation stepper, and GPU quota bars.',
    keyFiles: ['AdminPage.tsx', 'enterpriseSim.ts', 'components/EnterpriseLabSandbox.tsx'],
    patternTaught:
      'Fail-closed RBAC policies, server-side tenant chunk isolation, and one-time secret key hashing.',
  },
  {
    path: 'specs/ & .specify/',
    category: 'Spec Kit',
    purpose:
      'Project Constitution (v1.1.0) and chronological GitHub Spec Kit specs (001 through 012) from spec -> plan -> tasks.',
    keyFiles: [
      '.specify/memory/constitution.md',
      'specs/008-educational-retrieval-lab/spec.md',
      'specs/009-public-platform-handbook/spec.md',
      'specs/010-evaluation-learning-lab/spec.md',
      'specs/011-gateway-and-agent-labs/spec.md',
      'specs/012-observability-and-enterprise-labs/spec.md',
      'specs/014-retrieval-overhaul-and-faithfulness/spec.md',
    ],
    patternTaught:
      'Disciplined spec-driven AI engineering where every capability starts with clear contracts.',
  },
  {
    path: 'infra/terraform/, ops/ & scripts/',
    category: 'Infra & Ops',
    purpose:
      'AWS/Floci Terraform IaC (S3, Secrets Manager, RDS, Redis), OTel Collector config, k6 load suite, backup scripts & stack lifecycle.',
    keyFiles: [
      'infra/terraform/main.tf',
      'ops/otel-collector.yaml',
      'ops/backup/s3_backup.py',
      'scripts/stack_up.sh',
      'scripts/stack_down.sh',
    ],
    patternTaught:
      'One-command local Docker/Floci parity, SHA-256 verified S3 backups, and safe teardown.',
  },
  {
    path: 'tests/, docs/ & configs/',
    category: 'Tests & Docs',
    purpose:
      'Cross-platform Setup Guide, offline unit/security tests, Postgres integration tests, single-source Obsidian theme tokens, Living Learning Notebook, and capability guides.',
    keyFiles: [
      'docs/SETUP_GUIDE.md',
      'AGENTS.md',
      'CONTRIBUTING.md',
      'docs/LEARNING_NOTEBOOK.md',
      'configs/theme.json',
      'tests/unit/test_enterprise_bootstrap.py',
    ],
    patternTaught:
      'Fail-safe automated verification (>=75% branch coverage) paired with synchronized visual documentation.',
  },
]

export const HANDBOOK_CHAPTERS: HandbookChapter[] = [
  ...FOUNDATION_CHAPTERS,
  ...RAG_AND_AI_CHAPTERS,
  ...ENTERPRISE_AND_INFRA_CHAPTERS,
]
