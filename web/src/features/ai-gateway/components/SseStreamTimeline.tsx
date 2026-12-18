import { useState } from 'react'
import { useSound } from '../../../shared/sound/useSound'
import type { SseCapturedFrame } from '../gatewaySim'

export function SseStreamTimeline({ frames }: { frames: SseCapturedFrame[] }) {
  const [showRawJson, setShowRawJson] = useState(false)
  const { playToggle } = useSound()

  if (!frames.length) return null

  return (
    <details className="sse-timeline" open>
      <summary>
        <span>SSE Wire Frame Timeline ({frames.length} captured events)</span>
        <button
          type="button"
          className="secondary-button sse-json-btn"
          onClick={(event) => {
            event.preventDefault()
            const next = !showRawJson
            playToggle(next)
            setShowRawJson(next)
          }}
        >
          {showRawJson ? 'Hide frame JSON' : 'Show frame JSON'}
        </button>
      </summary>

      <ol className="sse-frame-list" aria-label="Captured Server-Sent Event frames">
        {frames.map((frame) => (
          <li className={`sse-frame-row sse-${frame.type}`} key={frame.id}>
            <div className="sse-frame-head">
              <span className="sse-type-pill">{frame.type}</span>
              <span className="sse-frame-summary">{frame.summary}</span>
              <small className="sse-frame-time">+{frame.elapsedMs} ms</small>
            </div>
            {showRawJson && (
              <pre className="sse-frame-json">{JSON.stringify(frame.payload, null, 2)}</pre>
            )}
          </li>
        ))}
      </ol>
    </details>
  )
}
