import { motion } from 'framer-motion'
import { useEffect, useId, useState } from 'react'
import { useSound } from '../../../shared/sound/useSound'
import type { HandbookDiagram } from '../handbookData'

const svgCache = new Map<string, string>()
let mermaidInitialized = false

export function MermaidDiagram({ diagram }: { diagram: HandbookDiagram }) {
  const reactId = useId().replace(/:/g, '')
  const { playClick, playSuccess, playToggle } = useSound()
  const [viewMode, setViewMode] = useState<'visual' | 'source'>('visual')
  const [copied, setCopied] = useState(false)
  const [renderState, setRenderState] = useState<{
    code: string
    svg: string | null
    failed: boolean
  } | null>(null)

  const cachedSvg = svgCache.get(diagram.code) ?? null
  const activeSvg =
    cachedSvg ?? (renderState && renderState.code === diagram.code ? renderState.svg : null)
  const hasFailed =
    !cachedSvg && renderState !== null && renderState.code === diagram.code && renderState.failed

  useEffect(() => {
    if (viewMode !== 'visual' || cachedSvg) return
    let active = true

    async function renderChart() {
      try {
        const mod = await import('mermaid')
        const mermaid = mod.default
        if (!mermaidInitialized) {
          mermaid.initialize({
            startOnLoad: false,
            securityLevel: 'strict',
            theme: 'base',
            themeVariables: {
              darkMode: true,
              background: '#101211',
              primaryColor: '#1d2418',
              primaryTextColor: '#eceee9',
              primaryBorderColor: '#6f8a46',
              lineColor: '#8b938d',
              secondaryColor: '#1c201d',
              secondaryTextColor: '#eceee9',
              tertiaryColor: '#161917',
              clusterBkg: '#161917',
              clusterBorder: '#3e4841',
              edgeLabelBackground: '#161917',
              fontFamily: "'DM Sans', system-ui, sans-serif",
            },
          })
          mermaidInitialized = true
        }
        const safeId = `fs_mermaid_${diagram.id}_${reactId}`
        const { svg } = await mermaid.render(safeId, diagram.code)
        if (!active) return
        svgCache.set(diagram.code, svg)
        setRenderState({ code: diagram.code, svg, failed: false })
      } catch {
        if (!active) return
        setRenderState({ code: diagram.code, svg: null, failed: true })
      }
    }

    void renderChart()
    return () => {
      active = false
    }
  }, [cachedSvg, diagram.code, diagram.id, reactId, viewMode])

  async function handleCopySource() {
    try {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        await navigator.clipboard.writeText(diagram.code)
      }
      setCopied(true)
      playSuccess()
      window.setTimeout(() => setCopied(false), 1800)
    } catch {
      playClick()
    }
  }

  return (
    <motion.section
      className="handbook-diagram-card"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, ease: 'easeOut' }}
    >
      <div className="handbook-diagram-head">
        <div>
          <span className="eyebrow">ARCHITECTURE DIAGRAM</span>
          <h3>{diagram.title}</h3>
          <p className="handbook-diagram-subtitle">{diagram.subtitle}</p>
        </div>
        <div className="handbook-diagram-actions">
          <div className="mode-group" role="group" aria-label={`View mode for ${diagram.title}`}>
            <button
              type="button"
              className={`mode-btn ${viewMode === 'visual' ? 'selected' : ''}`}
              onClick={() => {
                playToggle(true)
                setViewMode('visual')
              }}
            >
              Visual diagram
            </button>
            <button
              type="button"
              className={`mode-btn ${viewMode === 'source' ? 'selected' : ''}`}
              onClick={() => {
                playToggle(false)
                setViewMode('source')
              }}
            >
              Mermaid source
            </button>
          </div>
          <button type="button" className="secondary-btn" onClick={() => void handleCopySource()}>
            {copied ? 'Copied Mermaid' : 'Copy Mermaid'}
          </button>
        </div>
      </div>

      {viewMode === 'visual' ? (
        <div className="handbook-diagram-canvas">
          {activeSvg ? (
            <div
              className="mermaid-svg-host"
              aria-label={`${diagram.title} diagram`}
              dangerouslySetInnerHTML={{ __html: activeSvg }}
            />
          ) : hasFailed ? (
            <div className="handbook-diagram-fallback">
              <p className="handbook-muted">
                Visual SVG preview requires a full DOM SVG engine; inspect the Mermaid definition
                below or toggle Mermaid source.
              </p>
              <pre className="handbook-code-block">{diagram.code}</pre>
            </div>
          ) : (
            <p className="handbook-muted">Rendering interactive Mermaid diagram…</p>
          )}
        </div>
      ) : (
        <pre className="handbook-code-block" aria-label={`${diagram.title} mermaid source`}>
          {diagram.code}
        </pre>
      )}

      <ul className="handbook-walkthrough">
        {diagram.walkthrough.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ul>
    </motion.section>
  )
}
