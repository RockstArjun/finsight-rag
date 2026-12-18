import { useMemo } from 'react'
import type { Evidence } from '../../../shared/api/types'
import { useSound } from '../../../shared/sound/useSound'
import { parseGroundedCitations } from '../gatewaySim'

export function GroundedAnswerView({
  answer,
  evidence,
  highlightedChunkId,
  onSelectChunk,
}: {
  answer: string
  evidence: Evidence[]
  highlightedChunkId?: string | null
  onSelectChunk?: (chunkId: string) => void
}) {
  const { playClick } = useSound()
  const citations = useMemo(() => parseGroundedCitations(answer, evidence), [answer, evidence])

  if (!answer) return null

  return (
    <div className="grounded-answer-wrap">
      <div className="answer-text" aria-live="polite">
        {answer}
      </div>

      {citations.citedIds.length > 0 && (
        <div className="citation-strip" aria-label="Grounded citation verification">
          <small>
            CITATION AUDIT ({citations.verifiedIds.length} / {citations.citedIds.length} verified
            against retrieved chunks):
          </small>
          <div className="citation-chips">
            {citations.citedIds.map((chunkId) => {
              const verified = citations.verifiedIds.includes(chunkId)
              const active = highlightedChunkId === chunkId
              return verified ? (
                <button
                  key={chunkId}
                  type="button"
                  className={`citation-chip verified ${active ? 'active' : ''}`}
                  onClick={() => {
                    playClick()
                    onSelectChunk?.(chunkId)
                  }}
                >
                  ✓ {chunkId}
                </button>
              ) : (
                <span key={chunkId} className="citation-chip unverified">
                  ! {chunkId} (unverified)
                </span>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
