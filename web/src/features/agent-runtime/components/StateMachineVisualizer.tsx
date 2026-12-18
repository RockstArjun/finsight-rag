import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { useSound } from '../../../shared/sound/useSound'
import {
  AGENT_GUARDRAILS,
  ALLOWED_TRANSITIONS,
  PRIMARY_STATES,
  STATE_METADATA,
  TERMINAL_ALT_STATES,
  type AgentStateName,
} from '../agentSim'

function traceStatusSet(trace: { phase: string }[], current: AgentStateName): Set<AgentStateName> {
  const visited = new Set<AgentStateName>([current])
  for (const step of trace) {
    const lower = step.phase.toLowerCase()
    if (lower.includes('queued')) visited.add('queued')
    if (lower.includes('started') || lower.includes('running')) visited.add('running')
    if (lower.includes('retrieving') || lower.includes('calculating')) visited.add('retrieving')
    if (lower.includes('synthesizing')) visited.add('synthesizing')
    if (lower.includes('completed') || lower.includes('abstained')) visited.add('completed')
    if (lower.includes('cancelled')) visited.add('cancelled')
    if (lower.includes('failed')) visited.add('failed')
  }
  return visited
}

export function StateMachineVisualizer({
  currentStatus,
  trace = [],
  stepsUsed = 0,
  maxSteps = 8,
}: {
  currentStatus: AgentStateName
  trace?: { phase: string }[]
  stepsUsed?: number
  maxSteps?: number
}) {
  const [inspectedState, setInspectedState] = useState<AgentStateName | null>(null)
  const { playClick } = useSound()

  const activeInspection = inspectedState ?? currentStatus
  const visitedStates = useMemo(() => traceStatusSet(trace, currentStatus), [trace, currentStatus])
  const budgetRatio = maxSteps > 0 ? Math.min(1, Math.max(0, stepsUsed / maxSteps)) : 0
  const meta = STATE_METADATA[activeInspection]
  const nextStates = ALLOWED_TRANSITIONS[activeInspection]

  return (
    <div className="state-machine-card" aria-label="Controlled agent state machine diagram">
      <div className="state-machine-head">
        <span className="slot-rank-badge">STATE MACHINE · CLICK ANY STATE TO INSPECT</span>
        <span className="bench-latency-pill">
          Budget: {stepsUsed} / {maxSteps} steps (hard cap {AGENT_GUARDRAILS.maxSteps})
        </span>
      </div>

      <div className="metric-bar-track budget-track" aria-hidden="true">
        <motion.div
          className={`metric-bar-fill ${budgetRatio > 0.85 ? 'winner' : ''}`}
          initial={false}
          animate={{ scaleX: budgetRatio }}
          transition={{ duration: 0.24, ease: 'easeOut' }}
        />
      </div>

      <div className="state-machine-track">
        {PRIMARY_STATES.map((stateName, idx) => {
          const isCurrent = currentStatus === stateName
          const isVisited = visitedStates.has(stateName)
          const isInspected = activeInspection === stateName
          return (
            <div className="state-node-wrap" key={stateName}>
              <button
                type="button"
                className={`state-node ${isCurrent ? 'active' : ''} ${isVisited ? 'visited' : ''} ${isInspected ? 'inspected' : ''}`}
                aria-pressed={isInspected}
                onClick={() => {
                  playClick()
                  setInspectedState(stateName)
                }}
              >
                <small>{String(idx + 1).padStart(2, '0')}</small>
                <b>{stateName}</b>
              </button>
              {idx < PRIMARY_STATES.length - 1 && (
                <span className="state-arrow" aria-hidden="true">
                  →
                </span>
              )}
            </div>
          )
        })}

        <div className="state-alt-terminals">
          {TERMINAL_ALT_STATES.map((stateName) => {
            const isCurrent = currentStatus === stateName
            const isInspected = activeInspection === stateName
            return (
              <button
                key={stateName}
                type="button"
                className={`state-node terminal-alt state-${stateName} ${isCurrent ? 'active' : ''} ${isInspected ? 'inspected' : ''}`}
                aria-pressed={isInspected}
                onClick={() => {
                  playClick()
                  setInspectedState(stateName)
                }}
              >
                <small>ALT EXIT</small>
                <b>{stateName}</b>
              </button>
            )
          })}
        </div>
      </div>

      <div className="state-inspector">
        <div className="state-inspector-top">
          <strong>State: {meta.label}</strong>
          <small>
            Legal next transitions:{' '}
            {nextStates.length > 0 ? nextStates.join(', ') : 'none (terminal state)'}
          </small>
        </div>
        <p>{meta.purpose}</p>
        <small className="recovery-note">Recovery &amp; safety: {meta.recoveryRule}</small>
      </div>
    </div>
  )
}
