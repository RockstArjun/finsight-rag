import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { useSound } from '../../../shared/sound/useSound'
import {
  AGENT_GUARDRAILS,
  AGENT_SCENARIOS,
  SAMPLE_TOOL_PROBES,
  checkToolPolicy,
  computeGrowthRate,
  computeMargin,
  type AgentScenarioId,
} from '../agentSim'
import { StateMachineVisualizer } from './StateMachineVisualizer'

type AgentSandboxTab = 'replay' | 'calculator'

const SCENARIO_KEYS: AgentScenarioId[] = [
  'research_with_math',
  'comparison_interleaved',
  'empty_evidence_abstain',
  'guardrail_and_cancel',
]

export function AgentWalkthroughSandbox() {
  const [tab, setTab] = useState<AgentSandboxTab>('replay')
  const [scenarioId, setScenarioId] = useState<AgentScenarioId>('research_with_math')
  const [stepIndex, setStepIndex] = useState(0)

  const [growthStart, setGrowthStart] = useState('100')
  const [growthEnd, setGrowthEnd] = useState('125')
  const [marginNum, setMarginNum] = useState('180683')
  const [marginDenom, setMarginDenom] = useState('391035')
  const [selectedTool, setSelectedTool] = useState<string>('retrieve_evidence')

  const { playClick } = useSound()

  const scenario = AGENT_SCENARIOS[scenarioId]
  const currentStep = scenario.steps[Math.min(stepIndex, scenario.steps.length - 1)]
  const traceUpToStep = useMemo(
    () => scenario.steps.slice(0, stepIndex + 1).map((step) => ({ phase: step.phase })),
    [scenario.steps, stepIndex],
  )

  const growthResult = useMemo(
    () => computeGrowthRate(Number(growthStart), Number(growthEnd)),
    [growthStart, growthEnd],
  )
  const marginResult = useMemo(
    () => computeMargin(Number(marginNum), Number(marginDenom)),
    [marginNum, marginDenom],
  )
  const toolDecision = useMemo(() => checkToolPolicy(selectedTool), [selectedTool])

  function switchScenario(nextId: AgentScenarioId) {
    playClick()
    setScenarioId(nextId)
    setStepIndex(0)
  }

  return (
    <motion.div
      className="lab-sandbox-body"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, ease: 'easeOut' }}
    >
      <div className="lab-tab-row" role="tablist" aria-label="Agent runtime interactive tabs">
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'replay'}
          className={`facet-pill ${tab === 'replay' ? 'active' : ''}`}
          onClick={() => {
            playClick()
            setTab('replay')
          }}
        >
          State Machine Replay
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'calculator'}
          className={`facet-pill ${tab === 'calculator' ? 'active' : ''}`}
          onClick={() => {
            playClick()
            setTab('calculator')
          }}
        >
          Calculator &amp; Tool Allowlist
        </button>
      </div>

      {tab === 'replay' ? (
        <div className="agent-replay-panel">
          <div className="playground-toolbar">
            <div
              className="playground-presets"
              role="group"
              aria-label="Agent walkthrough scenarios"
            >
              {SCENARIO_KEYS.map((key) => (
                <button
                  key={key}
                  type="button"
                  className={`facet-pill ${scenarioId === key ? 'active' : ''}`}
                  aria-pressed={scenarioId === key}
                  onClick={() => switchScenario(key)}
                >
                  {AGENT_SCENARIOS[key].label}
                </button>
              ))}
            </div>

            <div className="walkthrough-controls">
              <button
                type="button"
                className="secondary-button"
                disabled={stepIndex <= 0}
                onClick={() => {
                  playClick()
                  setStepIndex((idx) => Math.max(0, idx - 1))
                }}
              >
                ← Prev step
              </button>
              <span className="step-counter">
                Step {stepIndex + 1} / {scenario.steps.length}
              </span>
              <button
                type="button"
                className="run-button"
                disabled={stepIndex >= scenario.steps.length - 1}
                onClick={() => {
                  playClick()
                  setStepIndex((idx) => Math.min(scenario.steps.length - 1, idx + 1))
                }}
              >
                Next step →
              </button>
              <button
                type="button"
                className="secondary-button"
                onClick={() => {
                  playClick()
                  setStepIndex(0)
                }}
              >
                Reset
              </button>
            </div>
          </div>

          <p className="playground-caption">{scenario.description}</p>

          <StateMachineVisualizer
            currentStatus={currentStep.status}
            trace={traceUpToStep}
            stepsUsed={currentStep.stepBudgetUsed}
            maxSteps={currentStep.maxSteps}
          />

          <div className="agent-step-readout" aria-label="Active scenario step details">
            <div className="agent-step-head">
              <b>Phase: {currentStep.phase}</b>
              <span className="snapshot-chip">Idempotency-Key: {scenario.idempotencyKey}</span>
            </div>
            <p>{currentStep.detail}</p>
            {currentStep.calculationResult && (
              <div className="calc-inline-badge">
                Deterministic math ({currentStep.calculationResult.tool}):{' '}
                <code>{currentStep.calculationResult.formula}</code>
              </div>
            )}
            <div className="agent-step-meta">
              <span>Tool invoked: {currentStep.toolUsed ?? 'none'}</span>
              <span>Evidence collected: {currentStep.evidenceCount} passages</span>
              <span>{currentStep.idempotencyNote}</span>
            </div>
          </div>
        </div>
      ) : (
        <div className="agent-tools-sandbox">
          <div className="calc-tester-grid">
            <div className="calc-card">
              <div className="panel-label">
                <span>PYTHON TOOL</span> calculate_growth_rate
              </div>
              <div className="calc-inputs-pair">
                <label>
                  Start value
                  <input
                    aria-label="Sandbox starting value"
                    inputMode="decimal"
                    value={growthStart}
                    onChange={(event) => setGrowthStart(event.target.value)}
                  />
                </label>
                <label>
                  End value
                  <input
                    aria-label="Sandbox ending value"
                    inputMode="decimal"
                    value={growthEnd}
                    onChange={(event) => setGrowthEnd(event.target.value)}
                  />
                </label>
              </div>
              {growthResult.ok ? (
                <div className="calc-output ok">
                  <b>{growthResult.value.toFixed(2)}%</b>
                  <code>{growthResult.formula}</code>
                </div>
              ) : (
                <p className="field-error">{growthResult.error}</p>
              )}
            </div>

            <div className="calc-card">
              <div className="panel-label">
                <span>PYTHON TOOL</span> calculate_margin
              </div>
              <div className="calc-inputs-pair">
                <label>
                  Numerator (e.g. gross profit)
                  <input
                    aria-label="Sandbox margin numerator"
                    inputMode="decimal"
                    value={marginNum}
                    onChange={(event) => setMarginNum(event.target.value)}
                  />
                </label>
                <label>
                  Denominator (e.g. revenue)
                  <input
                    aria-label="Sandbox margin denominator"
                    inputMode="decimal"
                    value={marginDenom}
                    onChange={(event) => setMarginDenom(event.target.value)}
                  />
                </label>
              </div>
              {marginResult.ok ? (
                <div className="calc-output ok">
                  <b>{marginResult.value.toFixed(2)}%</b>
                  <code>{marginResult.formula}</code>
                </div>
              ) : (
                <p className="field-error">{marginResult.error}</p>
              )}
            </div>
          </div>

          <div className="allowlist-tester" aria-label="Server tool allowlist policy tester">
            <div className="panel-label">
              <span>SECURITY GATE</span> SERVER TOOL ALLOWLIST POLICY
            </div>
            <p className="corpus-sub">
              Even if an LLM asks for shell or SQL access, <code>AgentRuntime._invoke_tool</code>{' '}
              rejects anything outside <code>ALLOWED_TOOLS</code> before execution. Hard limits: ≤
              {AGENT_GUARDRAILS.maxScopes} scopes · ≤{AGENT_GUARDRAILS.maxEvidencePerScope}{' '}
              passages/scope · ≤{AGENT_GUARDRAILS.maxSteps} steps · ≤
              {AGENT_GUARDRAILS.maxRuntimeSeconds}s.
            </p>
            <div className="allowlist-pills">
              {SAMPLE_TOOL_PROBES.map((toolName) => {
                const isSafe = AGENT_GUARDRAILS.allowedTools.includes(
                  toolName as (typeof AGENT_GUARDRAILS.allowedTools)[number],
                )
                return (
                  <button
                    key={toolName}
                    type="button"
                    className={`tool-probe-pill ${isSafe ? 'safe' : 'unsafe'} ${selectedTool === toolName ? 'selected' : ''}`}
                    aria-pressed={selectedTool === toolName}
                    onClick={() => {
                      playClick()
                      setSelectedTool(toolName)
                    }}
                  >
                    {toolName}
                  </button>
                )
              })}
            </div>

            <div className={`guardrail-verdict ${toolDecision.allowed ? 'ok' : 'err'}`}>
              <strong>
                {toolDecision.allowed ? 'ALLOWED' : 'BLOCKED'} · {toolDecision.category}
              </strong>
              <span>{toolDecision.reason}</span>
            </div>
          </div>
        </div>
      )}
    </motion.div>
  )
}
