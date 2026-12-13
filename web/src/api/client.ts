import type { Evaluation, EvaluationReport, Filters, Health, Mode, SearchResponse } from '../types'
const base = import.meta.env.VITE_API_BASE ?? ''
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${base}${path}`, { ...init, headers: { 'Content-Type': 'application/json', ...init?.headers } })
  if (!response.ok) { const body = await response.json().catch(() => null); throw new Error(body?.detail?.message ?? body?.detail ?? `Request failed (${response.status})`) }
  return response.json() as Promise<T>
}
export const getHealth = () => request<Health>('/api/v1/health')
export const getEvaluation = () => request<Evaluation>('/api/v1/evaluation/status')
export const getEvaluationReport = () => request<EvaluationReport>('/api/v1/evaluation/report')
export const search = (query: string, mode: Mode, filters: Filters, top_k = 8, expand_context = false) => request<SearchResponse>('/api/v1/retrieval/search', { method: 'POST', body: JSON.stringify({ query, mode, top_k, candidate_k: Math.max(24, top_k * 3), filters, expand_context }) })
