/* Offline Agent Runtime state machine, guardrails, calculator tools, and scenario replay. */

import type { AgentWorkflow } from '../../shared/api/types'

export type AgentStateName =
  | 'queued'
  | 'running'
  | 'retrieving'
  | 'synthesizing'
  | 'completed'
  | 'cancelled'
  | 'failed'

export type AgentScenarioId =
  | 'research_with_math'
  | 'comparison_interleaved'
  | 'empty_evidence_abstain'
  | 'guardrail_and_cancel'

export type AgentScenarioStep = {
  sequence: number
  status: AgentStateName
  phase: string
  detail: string
  stepBudgetUsed: number
  maxSteps: number
  toolUsed: string | null
  evidenceCount: number
  calculationResult?: { tool: string; formula: string; resultPercent: number }
  idempotencyNote: string
}

export type AgentScenario = {
  id: AgentScenarioId
  label: string
  description: string
  workflow: AgentWorkflow
  idempotencyKey: string
  steps: AgentScenarioStep[]
}

export type CalculatorOutcome =
  | { ok: true; value: number; formula: string }
  | { ok: false; error: string }

export type ToolPolicyDecision = {
  tool: string
  allowed: boolean
  category: string
  reason: string
}

export const AGENT_GUARDRAILS = {
  maxScopes: 4,
  maxEvidencePerScope: 8,
  maxSteps: 12,
  maxRuntimeSeconds: 300,
  allowedTools: ['retrieve_evidence', 'calculate_growth_rate', 'calculate_margin'],
} as const

export const PRIMARY_STATES: AgentStateName[] = [
  'queued',
  'running',
  'retrieving',
  'synthesizing',
  'completed',
]

export const TERMINAL_ALT_STATES: AgentStateName[] = ['cancelled', 'failed']

export const ALLOWED_TRANSITIONS: Record<AgentStateName, AgentStateName[]> = {
  queued: ['running', 'cancelled', 'failed'],
  running: ['retrieving', 'synthesizing', 'completed', 'failed', 'cancelled'],
  retrieving: ['retrieving', 'synthesizing', 'completed', 'failed', 'cancelled'],
  synthesizing: ['completed', 'failed', 'cancelled'],
  completed: [],
  failed: [],
  cancelled: [],
}

export const STATE_METADATA: Record<
  AgentStateName,
  { label: string; purpose: string; recoveryRule: string }
> = {
  queued: {
    label: 'queued',
    purpose: 'Validated run persisted with unique (org_id, Idempotency-Key) awaiting execution.',
    recoveryRule:
      'Marked failed (INTERRUPTED_ERROR) on crash restart so orphaned queues never linger.',
  },
  running: {
    label: 'running',
    purpose: 'Execution loop initialized with monotonic wall-clock deadline and step ceiling.',
    recoveryRule:
      'Can immediately transition to retrieving, synthesizing, completed, failed, or cancelled.',
  },
  retrieving: {
    label: 'retrieving',
    purpose:
      'Invokes allowlisted read-only retrieve_evidence per filing scope with tenant isolation.',
    recoveryRule: 'Re-enters retrieving for each comparison company (max 4 scopes).',
  },
  synthesizing: {
    label: 'synthesizing',
    purpose: 'Runs generation inside a daemon worker thread polled every 0.1s for cancellation.',
    recoveryRule: 'If cancelled mid-call, in-flight output is discarded before persistence.',
  },
  completed: {
    label: 'completed',
    purpose: 'Terminal success with verified citations or honest insufficient-evidence abstention.',
    recoveryRule:
      'Terminal state — immutable in PostgreSQL; identical Idempotency-Key replays return this row.',
  },
  cancelled: {
    label: 'cancelled',
    purpose: 'Terminal halt triggered cooperatively via POST /api/v1/agents/runs/{id}/cancel.',
    recoveryRule:
      'Worker SQL guards (`AND status != cancelled`) prevent background tasks overwriting cancellation.',
  },
  failed: {
    label: 'failed',
    purpose:
      'Terminal error when step limit, wall-clock deadline, or provider error aborts execution.',
    recoveryRule: 'Preserves partial trace steps for post-mortem debugging.',
  },
}

export function computeGrowthRate(startValue: number, endValue: number): CalculatorOutcome {
  if (!Number.isFinite(startValue) || !Number.isFinite(endValue)) {
    return { ok: false, error: 'Enter valid numeric start and end values.' }
  }
  if (startValue === 0) {
    return { ok: false, error: 'denominator must not be zero (start_value cannot be 0).' }
  }
  const value = ((endValue - startValue) / startValue) * 100
  return {
    ok: true,
    value,
    formula: `((${endValue} - ${startValue}) / ${startValue}) × 100 = ${value.toFixed(2)}%`,
  }
}

export function computeMargin(numerator: number, denominator: number): CalculatorOutcome {
  if (!Number.isFinite(numerator) || !Number.isFinite(denominator)) {
    return { ok: false, error: 'Enter valid numeric numerator and denominator values.' }
  }
  if (denominator === 0) {
    return { ok: false, error: 'denominator must not be zero (revenue/denominator cannot be 0).' }
  }
  const value = (numerator / denominator) * 100
  return {
    ok: true,
    value,
    formula: `(${numerator} / ${denominator}) × 100 = ${value.toFixed(2)}%`,
  }
}

export const SAMPLE_TOOL_PROBES = [
  'retrieve_evidence',
  'calculate_growth_rate',
  'calculate_margin',
  'run_shell',
  'drop_table',
] as const

export function checkToolPolicy(toolName: string): ToolPolicyDecision {
  if (toolName === 'retrieve_evidence') {
    return {
      tool: toolName,
      allowed: true,
      category: 'Read-only Retrieval',
      reason: 'Authorized via AgentRuntime.ALLOWED_TOOLS with mandatory tenant filter pushdown.',
    }
  }
  if (toolName === 'calculate_growth_rate' || toolName === 'calculate_margin') {
    return {
      tool: toolName,
      allowed: true,
      category: 'Deterministic Python Math',
      reason: 'Authorized read-only LangChain calculator; zero network or filesystem side effects.',
    }
  }
  return {
    tool: toolName,
    allowed: false,
    category: 'PermissionError (Blocked)',
    reason: `Blocked at server boundary: '${toolName}' is not in ALLOWED_TOOLS.`,
  }
}

export const AGENT_SCENARIOS: Record<AgentScenarioId, AgentScenario> = {
  research_with_math: {
    id: 'research_with_math',
    label: 'Research + Deterministic Math',
    description:
      'Retrieves filing passages first, executes exact Python growth math instead of guessing, and formats verified citations.',
    workflow: 'research',
    idempotencyKey: '8f14e45f-22a1-4c9a-9a10-aapl-growth',
    steps: [
      {
        sequence: 1,
        status: 'queued',
        phase: 'queued',
        detail: 'Validated RunRequest bounds (max_steps=8, top_k=5) and locked Idempotency-Key.',
        stepBudgetUsed: 0,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 0,
        idempotencyNote: 'First submission recorded for (org_id=acme, Idempotency-Key).',
      },
      {
        sequence: 2,
        status: 'running',
        phase: 'started',
        detail: 'Initialized wall-clock deadline (120s) and entered controlled execution loop.',
        stepBudgetUsed: 0,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 0,
        idempotencyNote: 'Re-submitting identical body during run returns existing run_id.',
      },
      {
        sequence: 3,
        status: 'retrieving',
        phase: 'retrieving',
        detail: 'Called retrieve_evidence on AAPL 10-K filings -> collected 5 top-k passages.',
        stepBudgetUsed: 1,
        maxSteps: 8,
        toolUsed: 'retrieve_evidence',
        evidenceCount: 5,
        idempotencyNote: 'Evidence chunks tagged with scope metadata.',
      },
      {
        sequence: 4,
        status: 'retrieving',
        phase: 'calculating',
        detail: 'Executed calculate_growth_rate(383285, 391035) outside the LLM -> +2.02%.',
        stepBudgetUsed: 2,
        maxSteps: 8,
        toolUsed: 'calculate_growth_rate',
        evidenceCount: 5,
        calculationResult: {
          tool: 'calculate_growth_rate',
          formula: '((391035 - 383285) / 383285) × 100 = 2.02%',
          resultPercent: 2.02199,
        },
        idempotencyNote: 'Exact calculation output stored before synthesis starts.',
      },
      {
        sequence: 5,
        status: 'synthesizing',
        phase: 'synthesizing',
        detail: 'Synthesized answer grounded in 5 passages + verified Python arithmetic.',
        stepBudgetUsed: 3,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 5,
        idempotencyNote: 'Cancellable helper thread polled every 0.1s.',
      },
      {
        sequence: 6,
        status: 'completed',
        phase: 'completed',
        detail: 'Formatted citations and committed terminal snapshot to Postgres.',
        stepBudgetUsed: 3,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 5,
        idempotencyNote: 'Completed snapshot cached cleanly against Idempotency-Key.',
      },
    ],
  },
  comparison_interleaved: {
    id: 'comparison_interleaved',
    label: 'AAPL vs MSFT Comparison',
    description:
      'Queries each company scope separately so one issuer never crowds out the other before synthesis.',
    workflow: 'comparison',
    idempotencyKey: 'c9f0f895-77b2-4e11-88a0-aapl-msft',
    steps: [
      {
        sequence: 1,
        status: 'queued',
        phase: 'queued',
        detail: 'Verified >= 2 scopes required for comparison (AAPL, MSFT <= 4 max).',
        stepBudgetUsed: 0,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 0,
        idempotencyNote: 'Request fingerprint locked.',
      },
      {
        sequence: 2,
        status: 'retrieving',
        phase: 'retrieving (scope 1/2)',
        detail: 'Scoped retrieve_evidence with filter ticker=AAPL -> 5 AAPL chunks.',
        stepBudgetUsed: 1,
        maxSteps: 8,
        toolUsed: 'retrieve_evidence',
        evidenceCount: 5,
        idempotencyNote: 'Scope isolation prevents Microsoft filings entering AAPL quota.',
      },
      {
        sequence: 3,
        status: 'retrieving',
        phase: 'retrieving (scope 2/2)',
        detail: 'Scoped retrieve_evidence with filter ticker=MSFT -> 5 MSFT chunks (10 total).',
        stepBudgetUsed: 2,
        maxSteps: 8,
        toolUsed: 'retrieve_evidence',
        evidenceCount: 10,
        idempotencyNote: 'State stayed in retrieving; balanced evidence pool ready.',
      },
      {
        sequence: 4,
        status: 'synthesizing',
        phase: 'synthesizing',
        detail: 'Drafted balanced side-by-side comparison citing both companies.',
        stepBudgetUsed: 3,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 10,
        idempotencyNote: 'Only allowlisted context passed to model.',
      },
      {
        sequence: 5,
        status: 'completed',
        phase: 'completed',
        detail: 'Completed comparison run with balanced multi-issuer citations.',
        stepBudgetUsed: 3,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 10,
        idempotencyNote: 'Terminal state persisted.',
      },
    ],
  },
  empty_evidence_abstain: {
    id: 'empty_evidence_abstain',
    label: 'Zero-Evidence Abstention',
    description:
      'When scoped retrieval finds zero chunks, AgentRuntime skips synthesis completely to prevent hallucination.',
    workflow: 'research',
    idempotencyKey: '45c48cce-19b8-44d0-zero-abstain',
    steps: [
      {
        sequence: 1,
        status: 'running',
        phase: 'started',
        detail: 'Started bounded research workflow.',
        stepBudgetUsed: 0,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 0,
        idempotencyNote: 'Normal run initialization.',
      },
      {
        sequence: 2,
        status: 'retrieving',
        phase: 'retrieving',
        detail: 'Queried filings for ticker=XYZ -> 0 matching passages returned.',
        stepBudgetUsed: 1,
        maxSteps: 8,
        toolUsed: 'retrieve_evidence',
        evidenceCount: 0,
        idempotencyNote: 'Empty evidence guard evaluated before calling any LLM.',
      },
      {
        sequence: 3,
        status: 'completed',
        phase: 'abstained',
        detail:
          'Abstained cleanly without calling LLM: "I could not find supporting filing evidence..."',
        stepBudgetUsed: 1,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 0,
        idempotencyNote: 'Notice state went retrieving -> completed (skipping synthesizing!).',
      },
    ],
  },
  guardrail_and_cancel: {
    id: 'guardrail_and_cancel',
    label: 'Cooperative Cancel Mid-Call',
    description:
      'Cancel signal aborts synthesis helper thread within 0.1s and guards SQL writes against late worker races.',
    workflow: 'research',
    idempotencyKey: 'd3d94468-90c4-41aa-cancel-demo',
    steps: [
      {
        sequence: 1,
        status: 'retrieving',
        phase: 'retrieving',
        detail: 'Collected 5 passages and incremented step budget (1 / 8).',
        stepBudgetUsed: 1,
        maxSteps: 8,
        toolUsed: 'retrieve_evidence',
        evidenceCount: 5,
        idempotencyNote: 'Running cleanly inside step limit.',
      },
      {
        sequence: 2,
        status: 'synthesizing',
        phase: 'synthesizing',
        detail: 'Launched synthesis thread while polling cancel_event every 100 ms.',
        stepBudgetUsed: 2,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 5,
        idempotencyNote: 'User clicked Cancel run in UI -> POST /cancel received.',
      },
      {
        sequence: 3,
        status: 'cancelled',
        phase: 'cancelled',
        detail:
          'Interrupted synthesis cleanly, discarded late output, and locked terminal cancelled row.',
        stepBudgetUsed: 2,
        maxSteps: 8,
        toolUsed: null,
        evidenceCount: 5,
        idempotencyNote: 'Further steps blocked because cancelled has no outgoing transitions.',
      },
    ],
  },
}

export const AGENT_GUIDED_PRESETS = [
  {
    id: 'aapl-growth',
    label: 'Apple Revenue + Growth %',
    workflow: 'research' as const,
    tickers: 'AAPL',
    calculation: true,
    startValue: '383285',
    endValue: '391035',
    query: 'Summarize Apple FY2024 net sales and verify YoY growth from the filing.',
  },
  {
    id: 'aapl-msft',
    label: 'AAPL vs MSFT Comparison',
    workflow: 'comparison' as const,
    tickers: 'AAPL, MSFT',
    calculation: false,
    startValue: '100',
    endValue: '110',
    query: 'Compare Apple and Microsoft cloud and services revenue momentum.',
  },
  {
    id: 'nvda-risks',
    label: 'Single-Scope Research',
    workflow: 'research' as const,
    tickers: 'NVDA',
    calculation: false,
    startValue: '100',
    endValue: '110',
    query: 'Summarize NVIDIA key supply and demand drivers in the latest filing.',
  },
]
