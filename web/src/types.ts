export type Mode = 'dense' | 'sparse' | 'hybrid' | 'reranked'
export type Filters = { ticker?: string; doc_type?: string; fiscal_year?: number; fiscal_period?: string; section?: string; filing_date?: Record<string, string> }
export type Evidence = { chunk_id: string; text: string; score?: number; fused_score?: number; rerank_score?: number; dense_rank?: number; sparse_rank?: number; metadata: Record<string, unknown>; context_chunks?: { chunk_id: string; text: string; metadata: Record<string, unknown> }[] }
export type SearchResponse = { status: 'ok' | 'empty'; query: string; mode: Mode; filters: Filters; results: Evidence[]; timings_ms: Record<string, number>; snapshot_id?: string | null }
export type Health = { status: string; qdrant: string; collection: string; corpus_count?: number | null; bm25: string; snapshot_id?: string | null }
export type Evaluation = { dataset_version: string; query_count: number; judged_query_count: number; evidence_judgment_count: number; quality_metrics_available: boolean; message: string }
export type EvaluationReport = { status: string; metrics: Record<string, number | null>; runs: { mode: string; metrics: Record<string, number | null> }[] }
