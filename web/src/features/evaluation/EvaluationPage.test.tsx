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

  it('supports interactive playground presets, slot reordering, and live rubric preview', async () => {
    render(<EvaluationPage />)
    expect(await screen.findByText('Reported sales were 42.')).toBeInTheDocument()

    // Buried Answer (#4) preset starts with Rank #4 grade 3 -> MRR 0.250
    expect(screen.getByTestId('playground-mrr')).toHaveTextContent('0.250')

    // Move Rank #4 up twice to Rank #2 -> MRR jumps to 0.500
    fireEvent.click(screen.getByRole('button', { name: 'Move rank 4 up' }))
    fireEvent.click(screen.getByRole('button', { name: 'Move rank 3 up' }))
    expect(screen.getByTestId('playground-mrr')).toHaveTextContent('0.500')

    // Switch to Perfect Rank #1 preset -> MRR 1.000 & Recall@5 1.000
    fireEvent.click(screen.getByRole('button', { name: 'Perfect Rank #1' }))
    expect(screen.getByTestId('playground-mrr')).toHaveTextContent('1.000')
    expect(screen.getByTestId('playground-recall5')).toHaveTextContent('1.000')

    // Toggle formula breakdown and playground collapse
    fireEvent.click(screen.getByRole('button', { name: 'Show formula math' }))
    expect(screen.getByText(/gain\(r\) =/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Hide playground' }))
    expect(screen.queryByTestId('playground-mrr')).not.toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Open playground' }))
    expect(screen.getByTestId('playground-mrr')).toBeInTheDocument()

    // Live rubric score preview updates immediately when grading candidate e1
    expect(screen.getByTestId('rubric-preview-mrr')).toHaveTextContent('—')
    fireEvent.change(screen.getByLabelText('Relevance for e1'), { target: { value: '3' } })
    expect(screen.getByTestId('rubric-preview-mrr')).toHaveTextContent('1.000')
    expect(screen.getByTestId('rubric-preview-recall5')).toHaveTextContent('1.000')
  })

  it('renders 4-mode benchmark visualizer, per-query slices, and jumps to selected query', async () => {
    const query2 = {
      ...query,
      id: 'q2',
      question: 'What was unanswerable risk exposure?',
      judgment_status: 'reviewed_no_relevant',
    }
    api.listEvaluationQueries.mockResolvedValue([query, query2])
    api.getEvaluationReport.mockResolvedValue({
      status: 'complete',
      snapshot_id: 'finsight_filings_module1_v2:demo',
      coverage: { queries: 2, judged_queries: 2, evidence_judgments: 4 },
      caveats: [],
      metrics: { 'recall@5': 0.5, 'recall@10': 0.8, mrr: 0.9, 'ndcg@10': 0.7 },
      runs: [
        {
          mode: 'dense',
          metrics: {
            eligible_queries: 1,
            'recall@5': 0.5,
            'recall@10': 0.85,
            mrr: 0.75,
            'ndcg@10': 0.65,
          },
          median_latency_ms: 112.4,
          p95_latency_ms: 350.0,
          error_count: 0,
          queries: [
            {
              query_id: 'q1',
              question: query.question,
              judgment_status: 'reviewed_evidence',
              latency_ms: 110,
              metrics: { 'recall@5': 0.5, 'recall@10': 0.85, mrr: 0.75, 'ndcg@10': 0.65 },
            },
            {
              query_id: 'q2',
              question: query2.question,
              judgment_status: 'reviewed_no_relevant',
              latency_ms: 95,
              metrics: { 'recall@5': null, 'recall@10': null, mrr: null, 'ndcg@10': null },
            },
          ],
        },
        {
          mode: 'reranked',
          metrics: {
            eligible_queries: 1,
            'recall@5': 0.45,
            'recall@10': 0.6,
            mrr: 0.95,
            'ndcg@10': 0.72,
          },
          median_latency_ms: 58100,
          p95_latency_ms: 120000,
          error_count: 0,
          queries: [
            {
              query_id: 'q1',
              question: query.question,
              judgment_status: 'reviewed_evidence',
              latency_ms: 58100,
              metrics: { 'recall@5': 0.45, 'recall@10': 0.6, mrr: 0.95, 'ndcg@10': 0.72 },
            },
            {
              query_id: 'q2',
              question: query2.question,
              judgment_status: 'reviewed_no_relevant',
              latency_ms: 42000,
              metrics: { 'recall@5': null, 'recall@10': null, mrr: null, 'ndcg@10': null },
            },
          ],
        },
      ],
    })

    render(<EvaluationPage />)
    expect(
      await screen.findByText(/Snapshot: finsight_filings_module1_v2:demo/),
    ).toBeInTheDocument()
    expect(screen.getByText('58.1 s med')).toBeInTheDocument()
    expect(screen.getByText('112 ms med')).toBeInTheDocument()
    expect(screen.getAllByText('#1 Best')).toHaveLength(1)

    // Switch metric to Recall@10 and check dense leads
    fireEvent.click(screen.getByRole('button', { name: 'Recall@10' }))
    expect(
      screen.getByText(/Fraction of known relevant evidence caught in the top 10/),
    ).toBeInTheDocument()

    // Filter per-query explorer to No relevant
    fireEvent.click(screen.getByRole('button', { name: 'No relevant' }))
    const inspectButtons = screen.getAllByRole('button', { name: 'Inspect & grade ↑' })
    expect(inspectButtons).toHaveLength(1)

    // Click Inspect & grade to switch the active query to q2
    fireEvent.click(inspectButtons[0])
    await waitFor(() => expect(api.getEvaluationCandidates).toHaveBeenCalledWith('q2', 'hybrid'))
    expect(screen.queryByText(/Phase \d/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/Module \d/i)).not.toBeInTheDocument()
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

  it('audits grounded claims, silent numeric hallucinations, and collapse in FaithfulnessSandbox', async () => {
    render(<EvaluationPage />)
    expect(await screen.findByText('Reported sales were 42.')).toBeInTheDocument()

    expect(screen.getByTestId('faithfulness-score')).toHaveTextContent('100%')
    expect(screen.getByTestId('faithfulness-numeric-accuracy')).toHaveTextContent('100%')

    fireEvent.click(screen.getByRole('button', { name: 'Silent Numeric Hallucination' }))
    expect(screen.getByTestId('faithfulness-score')).toHaveTextContent('50%')
    expect(screen.getByText('Numeric mismatch')).toBeInTheDocument()
    expect(screen.getByText(/Flagged: \$34\.1B/)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Hide fact-checker' }))
    expect(screen.queryByTestId('faithfulness-score')).not.toBeInTheDocument()
  })
})
