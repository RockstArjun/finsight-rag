export type RetrievalMode = 'dense' | 'sparse' | 'hybrid' | 'reranked'

export type Filters = {
  ticker?: string
  doc_type?: string
  fiscal_year?: number
  fiscal_period?: string
  section?: string
  filing_date?: Record<string, string>
}

export type Evidence = {
  chunk_id: string
  text: string
  score?: number
  fused_score?: number
  rerank_score?: number
  dense_rank?: number
  sparse_rank?: number
  metadata: Record<string, unknown>
  context_chunks?: { chunk_id: string; text: string; metadata: Record<string, unknown> }[]
  scope?: { ticker?: string; fiscal_year?: number; label?: string }
}

export type SearchResponse = {
  status: 'ok' | 'empty'
  query: string
  mode: RetrievalMode
  filters: Filters
  results: Evidence[]
  timings_ms: Record<string, number>
  snapshot_id?: string | null
}

export type Health = {
  status: string
  qdrant: string
  collection: string
  corpus_count?: number | null
  bm25: string
  snapshot_id?: string | null
  agent_run_store?: string | null
  auth_enabled?: boolean
  enterprise_store?: string
}

export type Role = 'viewer' | 'analyst' | 'admin'

export type Principal = {
  org_id: string
  org_slug: string
  org_name: string
  role: Role
  auth_type: 'jwt' | 'api_key' | 'local'
  user_id?: string | null
  email?: string | null
  key_id?: string | null
}

export type LoginResponse = {
  access_token: string
  token_type: 'bearer'
  expires_in: number
  principal: Principal
}

export type ApiKeyRecord = {
  key_id: string
  org_id: string
  name: string
  key_prefix: string
  role: Role
  expires_at?: number | null
  revoked_at?: number | null
  last_used_at?: number | null
  created_at: number
}

export type CreateApiKeyResponse = {
  key: ApiKeyRecord
  raw_key: string
}

export type RotateApiKeyResponse = {
  revoked_key_id: string
  key: ApiKeyRecord
  raw_key: string
}

export type PrivateDocument = {
  document_id: string
  org_id: string
  title: string
  filename: string
  ticker?: string | null
  doc_type: string
  checksum: string
  chunk_count: number
  status: string
  created_at: number
  updated_at: number
}

export type DeletePrivateDocumentResponse = {
  document_id: string
  status: string
  chunks_removed: number
}

export type QuotaStatus = {
  org_id: string
  usage_date: string
  limits: {
    retrieval: number
    chat: number
    agent_run: number
  }
  used: {
    retrieval: number
    chat: number
    agent_run: number
  }
  agent_run_retention_days: number
}

export type PurgeRunsResponse = {
  purged_count: number
  cutoff: string
}

export type AuditEvent = {
  event_id: string
  org_id?: string | null
  actor_type: string
  actor_id: string
  action: string
  resource_type: string
  resource_id?: string | null
  outcome: string
  metadata: Record<string, unknown>
  created_at: number
}

export type Evaluation = {
  dataset_version: string
  query_count: number
  judged_query_count: number
  evidence_judgment_count: number
  quality_metrics_available: boolean
  message: string
}

export type EvaluationReport = {
  status: string
  metrics: Record<string, number | null>
  runs: { mode: string; metrics: Record<string, number | null> }[]
  coverage: Record<string, number>
  caveats: string[]
}

export type EvaluationQuery = {
  id: string
  question: string
  category: string
  filters: Filters
  judgment_status: string
  qrel_count: number
  draft_qrel_count: number
  judged_evidence_count: number
  draft_judgment_count: number
  notes: string
  judgments: Record<string, number>
}

export type JudgmentResult = {
  id: string
  judgment_status: string
  qrel_count: number
  draft_qrel_count: number
  judgment_updated_at: string
}

export type EvaluationJob = {
  job_id: string | null
  status: 'idle' | 'queued' | 'running' | 'complete' | 'failed'
  started_at?: string | null
  completed_at?: string | null
  snapshot_id?: string | null
  modes: string[]
  progress: { completed: number; total: number }
  error?: string | null
}

export type GatewayProvider = {
  provider_id: string
  label: string
  configured_model: string
  models: string[]
  enabled: boolean
  ready: boolean
  status: string
  credential_env?: string | null
}

export type GatewayCatalog = {
  default_provider: string
  fallback_provider?: string | null
  providers: GatewayProvider[]
}

export type GatewayEvent =
  | {
      type: 'retrieval'
      snapshot_id: string | null
      mode: string
      evidence: Evidence[]
      timings_ms: Record<string, number>
    }
  | { type: 'text'; text: string }
  | {
      type: 'complete'
      provider_id: string
      model_id: string
      finish_reason?: string | null
      usage: {
        input_tokens: number | null
        output_tokens: number | null
        total_tokens: number | null
        provenance: string
      }
      cost: {
        amount: string | null
        currency: string | null
        price_table_version: string | null
        provenance: string
      }
      attempts: {
        provider_id: string
        model_id: string
        outcome: string
        duration_ms: number
        error_category?: string | null
      }[]
    }
  | { type: 'error'; category: string; message: string }

export type AgentWorkflow = 'research' | 'comparison'
export type AgentRun = {
  run_id: string
  workflow: AgentWorkflow
  query: string
  status:
    | 'queued'
    | 'running'
    | 'retrieving'
    | 'synthesizing'
    | 'completed'
    | 'failed'
    | 'cancelled'
  trace: { sequence: number; phase: string; detail: string }[]
  evidence: Evidence[]
  calculations: { tool: string; inputs: Record<string, number>; result_percent: number }[]
  answer: string
  error?: string | null
  created_at: number
  updated_at: number
}
