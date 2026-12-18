import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { useSound } from '../../../shared/sound/useSound'
import type { WaterfallSpanItem } from '../observabilitySim'

export function SpanWaterfallChart({
  spans,
  totalDurationMs,
}: {
  spans: WaterfallSpanItem[]
  totalDurationMs?: number
}) {
  const [selectedSpanId, setSelectedSpanId] = useState<string | null>(null)
  const { playClick } = useSound()

  const normalized = useMemo(() => {
    if (!spans.length) return []
    const minStart = Math.min(...spans.map((span) => span.started_at))
    const maxEnd = Math.max(...spans.map((span) => span.ended_at))
    const spanWindowMs = Math.max(
      totalDurationMs ?? 0,
      (maxEnd - minStart) * 1000,
      ...spans.map((span) => span.duration_ms),
      1,
    )
    return spans.map((span) => {
      const startMs = Math.max(0, (span.started_at - minStart) * 1000)
      const leftPct = Math.min(92, (startMs / spanWindowMs) * 100)
      const rawWidthPct = (span.duration_ms / spanWindowMs) * 100
      const widthPct = Math.min(100 - leftPct, Math.max(4, rawWidthPct))
      return { span, startMs, leftPct, widthPct }
    })
  }, [spans, totalDurationMs])

  const inspectedSpan = spans.find((item) => item.span_id === selectedSpanId) ?? spans[0] ?? null

  if (!spans.length) return null

  return (
    <div className="waterfall-chart" aria-label="Span execution Gantt timeline">
      <div className="waterfall-header">
        <span className="slot-rank-badge">SPAN WATERFALL TIMELINE · CLICK BAR FOR ATTRIBUTES</span>
        <span className="bench-latency-pill">
          Total window:{' '}
          {(totalDurationMs ?? normalized[normalized.length - 1]?.span.duration_ms ?? 0).toFixed(1)}{' '}
          ms
        </span>
      </div>

      <div className="waterfall-rows">
        {normalized.map(({ span, startMs, leftPct, widthPct }) => {
          const isSelected = inspectedSpan?.span_id === span.span_id
          return (
            <button
              key={span.span_id}
              type="button"
              className={`waterfall-row ${isSelected ? 'selected' : ''}`}
              aria-pressed={isSelected}
              onClick={() => {
                playClick()
                setSelectedSpanId(span.span_id)
              }}
            >
              <div className="waterfall-meta">
                <code>{span.name}</code>
                <span className={`span-kind-pill kind-${span.kind}`}>{span.kind}</span>
              </div>
              <div className="waterfall-bar-lane" aria-hidden="true">
                <div
                  className="waterfall-bar-slot"
                  style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                >
                  <motion.div
                    className={`waterfall-bar status-${span.status} kind-${span.kind}`}
                    initial={{ scaleX: 0 }}
                    animate={{ scaleX: 1 }}
                    transition={{ duration: 0.24, ease: 'easeOut' }}
                  />
                </div>
              </div>
              <div className="waterfall-timing">
                <b>{span.duration_ms.toFixed(1)} ms</b>
                <small>+{startMs.toFixed(0)} ms</small>
              </div>
            </button>
          )
        })}
      </div>

      {inspectedSpan && (
        <div className="waterfall-inspector">
          <div className="waterfall-inspector-head">
            <code>{inspectedSpan.name}</code>
            <span>
              Status: <b>{inspectedSpan.status}</b> · {inspectedSpan.duration_ms.toFixed(1)} ms
            </span>
          </div>
          <pre className="waterfall-attrs">{JSON.stringify(inspectedSpan.attributes, null, 2)}</pre>
        </div>
      )}
    </div>
  )
}
