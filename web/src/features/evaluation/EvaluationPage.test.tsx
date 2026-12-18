import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { EvaluationPage } from './EvaluationPage'

const api = vi.hoisted(() => ({
  getEvaluation: vi.fn(),
  getEvaluationCandidates: vi.fn(),
  getEvaluationJob: vi.fn(),
  getEvaluationReport: vi.fn(),
  listEvaluationQueries: vi.fn(),
  saveEvaluationJudgments: vi.fn(),
  startEvaluation: vi.fn(),
}))
vi.mock('../../shared/api/client', () => api)

const query = {
  id: 'q1',
  question: 'What were the reported sales?',
  category: 'table_lookup',
  filters: { ticker: 'ACME' },
  judgment_status: 'unreviewed_source_level_seed',
  qrel_count: 0,
  draft_qrel_count: 0,
  judged_evidence_count: 0,
  draft_judgment_count: 0,
  notes: '',
  judgments: {},
}
const candidates = {
  status: 'ok',
  query: query.question,
  mode: 'hybrid',
  filters: query.filters,
  results: [
    {
      chunk_id: 'e1',
      text: 'Reported sales were 42.',
      metadata: { ticker: 'ACME', doc_type: '10-K' },
      score: 0.9,
    },
  ],
  timings_ms: { retrieval: 10 },
  snapshot_id: 'demo:1',
}

beforeEach(() => {
  api.getEvaluation.mockResolvedValue({
    dataset_version: 'seed-v1',
    query_count: 1,
    judged_query_count: 0,
    evidence_judgment_count: 0,
    quality_metrics_available: false,
    message: 'Reviews are required.',
  })
  api.getEvaluationCandidates.mockResolvedValue(candidates)
  api.getEvaluationJob.mockResolvedValue({
    job_id: null,
    status: 'idle',
    modes: [],
    progress: { completed: 0, total: 0 },
  })
  api.getEvaluationReport.mockResolvedValue({
    status: 'not_run',
    coverage: {},
    caveats: [],
    metrics: {},
    runs: [],
  })
  api.listEvaluationQueries.mockResolvedValue([query])
  api.saveEvaluationJudgments.mockResolvedValue({
    id: 'q1',
    judgment_status: 'reviewed_evidence',
    qrel_count: 1,
    draft_qrel_count: 1,
    judgment_updated_at: 'now',
  })
  api.startEvaluation.mockResolvedValue({
    job_id: 'job-1',
    status: 'queued',
    modes: ['hybrid'],
    progress: { completed: 0, total: 1 },
  })
})
afterEach(cleanup)

describe('evaluation review page', () => {
  it('lets a reviewer save an explicit evidence judgment and start a run', async () => {
    render(<EvaluationPage />)
    expect(await screen.findByText('Reported sales were 42.')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Relevance for e1'), { target: { value: '3' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save draft' }))
    await waitFor(() =>
      expect(api.saveEvaluationJudgments).toHaveBeenCalledWith('q1', { e1: 3 }, false, ''),
    )
    fireEvent.click(screen.getByRole('button', { name: 'Complete review' }))
    await waitFor(() =>
      expect(api.saveEvaluationJudgments).toHaveBeenCalledWith('q1', { e1: 3 }, true, ''),
    )
    fireEvent.click(screen.getByRole('button', { name: 'Run all modes' }))
    await waitFor(() => expect(api.startEvaluation).toHaveBeenCalled())
  })

  it('shows retrieval errors and offers 1-click BM25 fallback without Module labels', async () => {
    api.getEvaluationCandidates.mockRejectedValueOnce(new Error('Ollama unavailable'))
    render(<EvaluationPage />)
    expect(screen.queryByText(/MODULE 0/i)).not.toBeInTheDocument()
    expect(await screen.findByRole('alert')).toHaveTextContent('Ollama unavailable')
    fireEvent.click(screen.getByRole('button', { name: /switch to bm25/i }))
    expect(await screen.findByText('Reported sales were 42.')).toBeInTheDocument()
    expect(api.getEvaluationCandidates).toHaveBeenLastCalledWith('q1', 'sparse')
  })
})
