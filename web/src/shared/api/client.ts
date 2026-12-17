import type {
  AgentRun,
  ApiKeyRecord,
  AuditEvent,
  CreateApiKeyResponse,
  DeletePrivateDocumentResponse,
  Evaluation,
  EvaluationJob,
  EvaluationQuery,
  EvaluationReport,
  Filters,
  GatewayCatalog,
  GatewayEvent,
  Health,
  JudgmentResult,
  LoginResponse,
  Principal,
  PrivateDocument,
  PurgeRunsResponse,
  QuotaStatus,
  RetrievalMode,
  Role,
  RotateApiKeyResponse,
  SearchResponse,
} from './types'
import { getAuthToken, notifyAuthExpired } from './authStorage'

const base = import.meta.env.VITE_API_BASE ?? ''

function authHeaders(): Record<string, string> {
  const token = getAuthToken()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${base}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...authHeaders(), ...init?.headers },
  })
  if (response.status === 401 && path !== '/api/v1/auth/login') {
    notifyAuthExpired()
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const message = body?.detail?.message ?? body?.detail ?? `Request failed (${response.status})`
    throw new Error(typeof message === 'string' ? message : 'The API request failed.')
  }
  return response.json() as Promise<T>
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  body: JSON.stringify(body),
})

export const getHealth = () => request<Health>('/api/v1/health')
export const getEvaluation = () => request<Evaluation>('/api/v1/evaluation/status')
export const getEvaluationReport = () => request<EvaluationReport>('/api/v1/evaluation/report')
export const listEvaluationQueries = () => request<EvaluationQuery[]>('/api/v1/evaluation/queries')
export const getEvaluationJob = () => request<EvaluationJob>('/api/v1/evaluation/run')
export const getGatewayCatalog = () => request<GatewayCatalog>('/api/v1/gateway/providers')

export const createAgentRun = (body: Record<string, unknown>, idempotencyKey: string) =>
  request<AgentRun>('/api/v1/agents/runs', {
    ...json('POST', body),
    headers: { 'Content-Type': 'application/json', 'Idempotency-Key': idempotencyKey },
  })
export const getAgentRun = (runId: string) =>
  request<AgentRun>(`/api/v1/agents/runs/${encodeURIComponent(runId)}`)
export const cancelAgentRun = (runId: string) =>
  request<AgentRun>(`/api/v1/agents/runs/${encodeURIComponent(runId)}/cancel`, { method: 'POST' })

export const search = (
  query: string,
  mode: RetrievalMode,
  filters: Filters,
  top_k = 8,
  expand_context = false,
) =>
  request<SearchResponse>(
    '/api/v1/retrieval/search',
    json('POST', {
      query,
      mode,
      top_k,
      candidate_k: Math.max(24, top_k * 3),
      filters,
      expand_context,
    }),
  )

export const getEvaluationCandidates = (queryId: string, mode: RetrievalMode, topK = 10) =>
  request<SearchResponse>(
    `/api/v1/evaluation/queries/${encodeURIComponent(queryId)}/candidates?mode=${mode}&top_k=${topK}`,
  )

export const saveEvaluationJudgments = (
  queryId: string,
  evidence_grades: Record<string, number>,
  complete: boolean,
  notes = '',
) =>
  request<JudgmentResult>(
    `/api/v1/evaluation/queries/${encodeURIComponent(queryId)}/judgments`,
    json('PUT', { evidence_grades, complete, notes }),
  )

export const startEvaluation = (modes: RetrievalMode[], candidate_k = 24) =>
  request<EvaluationJob>('/api/v1/evaluation/run', json('POST', { modes, candidate_k }))

export const login = (email: string, password: string) =>
  request<LoginResponse>('/api/v1/auth/login', json('POST', { email, password }))

export const getAuthMe = () => request<{ principal: Principal }>('/api/v1/auth/me')

export const listApiKeys = () => request<ApiKeyRecord[]>('/api/v1/admin/keys')

export const createApiKey = (name: string, role: Role, expiresInDays?: number) =>
  request<CreateApiKeyResponse>(
    '/api/v1/admin/keys',
    json('POST', { name, role, ...(expiresInDays ? { expires_in_days: expiresInDays } : {}) }),
  )

export const rotateApiKey = (keyId: string) =>
  request<RotateApiKeyResponse>(`/api/v1/admin/keys/${encodeURIComponent(keyId)}/rotate`, {
    method: 'POST',
  })

export const revokeApiKey = (keyId: string) =>
  request<{ key: ApiKeyRecord }>(`/api/v1/admin/keys/${encodeURIComponent(keyId)}/revoke`, {
    method: 'POST',
  })

export const listPrivateDocuments = () => request<PrivateDocument[]>('/api/v1/admin/documents')

export const uploadPrivateDocument = (payload: {
  title: string
  filename: string
  content: string
  ticker?: string
  doc_type?: string
}) => request<PrivateDocument>('/api/v1/admin/documents', json('POST', payload))

export const deletePrivateDocument = (documentId: string) =>
  request<DeletePrivateDocumentResponse>(
    `/api/v1/admin/documents/${encodeURIComponent(documentId)}`,
    { method: 'DELETE' },
  )

export const getQuotas = () => request<QuotaStatus>('/api/v1/admin/quotas')

export const updateQuotas = (payload: {
  daily_retrieval_limit?: number
  daily_chat_limit?: number
  daily_agent_run_limit?: number
  agent_run_retention_days?: number
}) => request<QuotaStatus>('/api/v1/admin/quotas', json('PUT', payload))

export const purgeAgentRuns = (olderThanDays?: number) =>
  request<PurgeRunsResponse>(
    '/api/v1/admin/runs/purge',
    json('POST', olderThanDays !== undefined ? { older_than_days: olderThanDays } : {}),
  )

export const listAuditEvents = (limit = 50, action?: string) => {
  const params = new URLSearchParams({ limit: String(limit) })
  if (action && action.trim()) params.set('action', action.trim())
  return request<AuditEvent[]>(`/api/v1/admin/audit?${params.toString()}`)
}

export async function streamResearchChat(
  body: {
    query: string
    provider_id: string
    model_id: string
    mode: RetrievalMode
    filters: Filters
    top_k: number
    max_output_tokens: number
  },
  onEvent: (event: GatewayEvent) => void,
  signal?: AbortSignal,
) {
  const response = await fetch(`${base}/api/v1/gateway/chat/stream`, {
    ...json('POST', body),
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      ...authHeaders(),
    },
    signal,
  })
  if (response.status === 401) {
    notifyAuthExpired()
  }
  if (!response.ok || !response.body) {
    const errBody =
      typeof response.json === 'function' ? await response.json().catch(() => null) : null
    const msg = errBody?.detail ?? `Research chat failed (${response.status}).`
    throw new Error(typeof msg === 'string' ? msg : `Research chat failed (${response.status}).`)
  }
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  const dispatch = (frame: string) => {
    const data = frame
      .split('\n')
      .filter((line) => line.startsWith('data:'))
      .map((line) => line.slice(5).trimStart())
      .join('\n')
    if (data) onEvent(JSON.parse(data) as GatewayEvent)
  }

  try {
    while (true) {
      const { value, done } = await reader.read()
      buffer += decoder.decode(value, { stream: !done }).replaceAll('\r\n', '\n')
      const frames = buffer.split('\n\n')
      buffer = frames.pop() ?? ''
      frames.forEach(dispatch)
      if (done) break
    }
    if (buffer.trim()) dispatch(buffer)
  } finally {
    reader.releaseLock()
  }
}
