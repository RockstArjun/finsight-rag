import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { ObservabilityPage } from './ObservabilityPage'
import * as client from '../../shared/api/client'

const adminPrincipal = {
  org_id: 'org-1',
  org_slug: 'acme',
  org_name: 'Acme Capital',
  role: 'admin' as const,
  auth_type: 'jwt' as const,
  user_id: 'u-1',
  email: 'admin@acme.com',
}

const viewerPrincipal = {
  ...adminPrincipal,
  role: 'viewer' as const,
  email: 'viewer@acme.com',
}

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

describe('ObservabilityPage', () => {
  it('denies viewer role cleanly in auth-enabled mode', () => {
    render(<ObservabilityPage authEnabled principal={viewerPrincipal} />)
    expect(screen.getByText(/access restricted/i)).toBeInTheDocument()
  })

  it('renders KPIs, active alerts, trace waterfall spans, OTLP JSON, threshold updates, and purge', async () => {
    vi.spyOn(client, 'getObservabilitySummary').mockResolvedValue({
      org_id: 'org-1',
      window_hours: 24,
      total_traces: 4,
      error_count: 1,
      cancelled_count: 0,
      error_rate_pct: 25,
      fallback_count: 1,
      fallback_rate_pct: 25,
      retry_count: 2,
      p50_latency_ms: 120,
      p95_latency_ms: 850,
      avg_latency_ms: 300,
      stage_avg_ms: { retrieval: 42.5, provider: 210.0, citation: 2.1 },
      input_tokens: 500,
      output_tokens: 180,
      total_tokens: 680,
      total_cost_usd: 0.0124,
      avg_citation_coverage_pct: 92.5,
      invalid_citation_count: 1,
      latest_eval_metrics: { mrr: 0.78 },
      thresholds: {
        org_id: 'org-1',
        max_p95_latency_ms: 5000,
        max_error_rate_pct: 10,
        max_fallback_rate_pct: 25,
        min_citation_coverage_pct: 50,
        max_daily_cost_usd: 50,
        retention_days: 30,
        updated_at: 100,
      },
      alerts: [
        {
          metric: 'error_rate_pct',
          severity: 'critical',
          message: 'Error rate (25.0%) exceeds threshold (10.0%).',
          observed_value: 25,
          threshold_value: 10,
        },
      ],
    })
    vi.spyOn(client, 'listObservabilityTraces').mockResolvedValue([
      {
        trace_id: 'abcdef1234567890abcdef1234567890',
        correlation_id: 'corr-1234567890',
        org_id: 'org-1',
        user_id: 'u-1',
        operation: 'gateway.chat',
        endpoint: '/api/v1/gateway/chat/stream',
        status: 'ok',
        error_category: null,
        duration_ms: 340.5,
        input_tokens: 200,
        output_tokens: 80,
        total_tokens: 280,
        cost_usd: 0.004,
        retry_count: 1,
        fallback_used: true,
        citation_count: 2,
        invalid_citation_count: 0,
        citation_coverage: 1,
        evidence_count: 2,
        attributes: { mode: 'hybrid' },
        started_at: 10,
        ended_at: 11,
      },
    ])
    vi.spyOn(client, 'getObservabilityTrace').mockResolvedValue({
      trace: {
        trace_id: 'abcdef1234567890abcdef1234567890',
        correlation_id: 'corr-1234567890',
        org_id: 'org-1',
        user_id: 'u-1',
        operation: 'gateway.chat',
        endpoint: '/api/v1/gateway/chat/stream',
        status: 'ok',
        duration_ms: 340.5,
        input_tokens: 200,
        output_tokens: 80,
        total_tokens: 280,
        cost_usd: 0.004,
        retry_count: 1,
        fallback_used: true,
        citation_count: 2,
        invalid_citation_count: 0,
        citation_coverage: 1,
        evidence_count: 2,
        attributes: {},
        started_at: 10,
        ended_at: 11,
      },
      spans: [
        {
          span_id: 'sp-1',
          trace_id: 'abcdef1234567890abcdef1234567890',
          org_id: 'org-1',
          name: 'provider.attempt.openai',
          kind: 'provider',
          status: 'ok',
          duration_ms: 190.2,
          attributes: { is_fallback: true },
          started_at: 10,
          ended_at: 10.2,
        },
      ],
    })
    vi.spyOn(client, 'getObservabilityTraceOtlp').mockResolvedValue({
      resourceSpans: [{ scopeSpans: [] }],
    })
    vi.spyOn(client, 'updateAlertThresholds').mockResolvedValue({
      org_id: 'org-1',
      max_p95_latency_ms: 3000,
      max_error_rate_pct: 5,
      max_fallback_rate_pct: 25,
      min_citation_coverage_pct: 50,
      max_daily_cost_usd: 50,
      retention_days: 30,
      updated_at: 200,
    })
    vi.spyOn(client, 'purgeTelemetry').mockResolvedValue({
      purged_count: 2,
      cutoff: '2026-11-18T00:00:00Z',
    })

    render(<ObservabilityPage authEnabled principal={adminPrincipal} />)

    expect(await screen.findByText(/Error rate \(25\.0%\) exceeds threshold/i)).toBeInTheDocument()
    expect(screen.getAllByText('gateway.chat').length).toBeGreaterThanOrEqual(2)

    fireEvent.click(screen.getByRole('button', { name: /inspect spans/i }))
    expect(await screen.findByText(/SPAN WATERFALL TIMELINE/i)).toBeInTheDocument()
    expect(screen.getAllByText('provider.attempt.openai').length).toBeGreaterThanOrEqual(1)

    fireEvent.click(screen.getByRole('button', { name: /view otlp json/i }))
    expect(await screen.findByText(/"resourceSpans"/i)).toBeInTheDocument()

    fireEvent.change(screen.getByDisplayValue('5000'), { target: { value: '3000' } })
    fireEvent.click(screen.getByRole('button', { name: /save thresholds/i }))
    await waitFor(() => expect(client.updateAlertThresholds).toHaveBeenCalled())
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Alert thresholds and retention policy updated.',
    )

    fireEvent.click(screen.getByRole('button', { name: /purge expired telemetry/i }))
    expect(await screen.findByRole('status')).toHaveTextContent('Purged 2 expired trace(s)')
  })

  it('validates citations, previews PII redaction, and switches offline waterfall scenarios', () => {
    vi.spyOn(client, 'getObservabilitySummary').mockResolvedValue({
      org_id: 'org-1',
      window_hours: 24,
      total_traces: 0,
      error_count: 0,
      cancelled_count: 0,
      error_rate_pct: 0,
      fallback_count: 0,
      fallback_rate_pct: 0,
      retry_count: 0,
      p50_latency_ms: 0,
      p95_latency_ms: 0,
      avg_latency_ms: 0,
      stage_avg_ms: {},
      input_tokens: 0,
      output_tokens: 0,
      total_tokens: 0,
      total_cost_usd: 0,
      avg_citation_coverage_pct: 100,
      invalid_citation_count: 0,
      latest_eval_metrics: {},
      thresholds: {
        org_id: 'org-1',
        max_p95_latency_ms: 5000,
        max_error_rate_pct: 10,
        max_fallback_rate_pct: 25,
        min_citation_coverage_pct: 50,
        max_daily_cost_usd: 50,
        retention_days: 30,
        updated_at: 100,
      },
      alerts: [],
    })
    vi.spyOn(client, 'listObservabilityTraces').mockResolvedValue([])

    render(<ObservabilityPage authEnabled={false} principal={null} />)

    // Citation Validator starts at 100.0%
    expect(screen.getByTestId('citation-cov-score')).toHaveTextContent('100.0%')
    fireEvent.click(screen.getByRole('button', { name: 'Hallucinated ID Injected' }))
    expect(screen.getByTestId('citation-cov-score')).toHaveTextContent('50.0%')
    expect(screen.getByText(/! unknown \/ hallucinated: fabricated-999/)).toBeInTheDocument()

    // Switch to PII Redaction & Waterfall tab
    fireEvent.click(screen.getByRole('tab', { name: 'PII Redaction & Waterfall' }))
    expect(screen.getByText(/Dropped keys \(5\)/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Rate-Limit Fallback \+ Citation Alert/ }))
    expect(screen.getAllByText('provider.attempt.gemini').length).toBeGreaterThanOrEqual(1)
    expect(screen.queryByText(/Module \d|Phase \d/i)).not.toBeInTheDocument()
  })
})
