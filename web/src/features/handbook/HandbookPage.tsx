import { motion } from 'framer-motion'
import { useMemo, useState } from 'react'
import type { Health } from '../../shared/api/types'
import { useSound } from '../../shared/sound/useSound'
import {
  CREATOR_RECOGNITION,
  HANDBOOK_CHAPTERS,
  HANDBOOK_DIAGRAMS,
  type StarterAccountCard,
} from './handbookData'
import { MermaidDiagram } from './components/MermaidDiagram'
import { ProjectMapExplorer } from './components/ProjectMapExplorer'
import { RoleCredentialsSection } from './components/RoleCredentialsSection'

export function HandbookPage({
  mode = 'workspace',
  health,
  initialChapterId,
  onBackToSignIn,
  onTryCredentials,
}: {
  mode?: 'public' | 'workspace'
  health?: Health | null
  initialChapterId?: string
  onBackToSignIn?: () => void
  onTryCredentials?: (account: StarterAccountCard) => void
}) {
  const { soundEnabled, toggleSound, playClick, playSuccess } = useSound()
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedChapterId, setSelectedChapterId] = useState<string>(
    initialChapterId ?? HANDBOOK_CHAPTERS[0].id,
  )
  const [copiedExampleId, setCopiedExampleId] = useState<string | null>(null)

  const filteredChapters = useMemo(() => {
    const query = searchTerm.trim().toLowerCase()
    if (!query) return HANDBOOK_CHAPTERS
    return HANDBOOK_CHAPTERS.filter((ch) => {
      const haystack = [
        ch.number,
        ch.badge,
        ch.title,
        ch.subtitle,
        ch.realWorldProblem,
        ch.analogy,
        ...ch.glossary.map((g) => `${g.term} ${g.meaning}`),
        ...ch.steps.map((s) => `${s.title} ${s.detail} ${s.artifact ?? ''}`),
        ...ch.sections.flatMap((s) => [
          s.heading,
          s.summary,
          ...s.bullets.map((b) => `${b.label} ${b.detail} ${(b.files ?? []).join(' ')}`),
        ]),
        ch.workedExample.title,
        ch.workedExample.explanation,
        ch.workedExample.snippet,
        ch.tryIt.title,
        ...ch.tryIt.actions,
        ...ch.takeaways,
      ]
        .join(' ')
        .toLowerCase()
      return haystack.includes(query)
    })
  }, [searchTerm])

  const activeChapter =
    filteredChapters.find((ch) => ch.id === selectedChapterId) ??
    filteredChapters[0] ??
    HANDBOOK_CHAPTERS[0]

  const globalIndex = HANDBOOK_CHAPTERS.findIndex((ch) => ch.id === activeChapter.id)
  const prevChapter = globalIndex > 0 ? HANDBOOK_CHAPTERS[globalIndex - 1] : null
  const nextChapter =
    globalIndex >= 0 && globalIndex < HANDBOOK_CHAPTERS.length - 1
      ? HANDBOOK_CHAPTERS[globalIndex + 1]
      : null
  const progressPct = Math.round(((globalIndex + 1) / HANDBOOK_CHAPTERS.length) * 100)

  function selectChapter(chapterId: string) {
    playClick()
    setSelectedChapterId(chapterId)
    if (typeof window !== 'undefined' && typeof window.scrollTo === 'function') {
      try {
        window.scrollTo({ top: 0, behavior: 'smooth' })
      } catch {
        // Ignore jsdom not-implemented scrollTo
      }
    }
  }

  async function handleCopyExample(chapterId: string, snippet: string) {
    try {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        await navigator.clipboard.writeText(snippet)
      }
      setCopiedExampleId(chapterId)
      playSuccess()
      window.setTimeout(
        () => setCopiedExampleId((prev) => (prev === chapterId ? null : prev)),
        1800,
      )
    } catch {
      playClick()
    }
  }

  return (
    <div className={mode === 'public' ? 'handbook-public-shell' : 'handbook-workspace-shell'}>
      {mode === 'public' && (
        <header className="handbook-public-header">
          <div className="handbook-public-brand">
            <span className="brand-mark">F</span>
            <div>
              <strong>
                finsight<span className="brand-muted"> / platform handbook</span>
              </strong>
              <small className="handbook-public-sub">
                Public Educational Guide · Accessible Without Sign-In
              </small>
            </div>
          </div>
          <div className="handbook-public-actions">
            <button
              type="button"
              className={`sound-toggle ${soundEnabled ? 'active' : ''}`}
              aria-pressed={soundEnabled}
              onClick={toggleSound}
              title="Mute or unmute subtle interface sound cues"
            >
              <span aria-hidden="true">{soundEnabled ? '🔊' : '🔇'}</span> Sound:{' '}
              {soundEnabled ? 'ON' : 'OFF'}
            </button>
            {onBackToSignIn && (
              <button
                type="button"
                className="run-button handbook-signin-btn"
                onClick={() => {
                  playClick()
                  onBackToSignIn()
                }}
              >
                {health?.auth_enabled ? 'Sign In to Workspace' : 'Open Retrieval Lab'}
              </button>
            )}
          </div>
        </header>
      )}

      <div className="handbook-hero">
        <div className="handbook-hero-copy">
          <span className="eyebrow">OPEN-SOURCE ARCHITECTURAL BOOK · BEGINNER TO PRODUCTION</span>
          <h1>
            Learn every layer of <em>FinSight.</em>
          </h1>
          <p className="subtitle">
            Designed for first-time learners and AI engineers: each chapter pairs real-world
            intuition with plain-English glossaries, step-by-step traces, worked math/API examples,
            Mermaid diagrams, and live copyable demo accounts.
          </p>
        </div>
        <aside className="handbook-recognition-card" aria-label="Creator recognition and license">
          <span className="eyebrow">CREATED &amp; OPEN-SOURCED BY</span>
          <strong>{CREATOR_RECOGNITION.name}</strong>
          <p>{CREATOR_RECOGNITION.licenseTitle}</p>
          <div className="creator-links">
            <a href={CREATOR_RECOGNITION.repoUrl} target="_blank" rel="noreferrer">
              GitHub Repository
            </a>
            <span aria-hidden="true">·</span>
            <a href={CREATOR_RECOGNITION.githubUrl} target="_blank" rel="noreferrer">
              GitHub Profile
            </a>
            <span aria-hidden="true">·</span>
            <a href={CREATOR_RECOGNITION.linkedinUrl} target="_blank" rel="noreferrer">
              LinkedIn Profile
            </a>
          </div>
        </aside>
      </div>

      <div className="handbook-layout">
        <aside className="handbook-toc" aria-label="Handbook chapters">
          <div className="handbook-toc-search">
            <label htmlFor="handbook-search-input" className="eyebrow">
              SEARCH HANDBOOK
            </label>
            <input
              id="handbook-search-input"
              type="search"
              placeholder="Search roles, RRF, MRR, JWT, Terraform…"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
            />
          </div>

          <div className="handbook-progress-wrap" aria-label="Reading progress">
            <div className="handbook-progress-meta">
              <span>
                Chapter {activeChapter.number} / {HANDBOOK_CHAPTERS.length}
              </span>
              <span>{progressPct}%</span>
            </div>
            <div className="handbook-progress-track">
              <div className="handbook-progress-fill" style={{ width: `${progressPct}%` }} />
            </div>
          </div>

          <nav className="handbook-toc-list" aria-label="Chapter table of contents">
            {filteredChapters.length === 0 ? (
              <p className="handbook-muted">
                No chapters matched &ldquo;{searchTerm}&rdquo;. Clear search to view all chapters.
              </p>
            ) : (
              filteredChapters.map((chapter) => {
                const isActive = chapter.id === activeChapter.id
                return (
                  <button
                    key={chapter.id}
                    type="button"
                    className={`handbook-toc-btn ${isActive ? 'active' : ''}`}
                    aria-current={isActive ? 'step' : undefined}
                    onClick={() => selectChapter(chapter.id)}
                  >
                    <span className="toc-num">{chapter.number}</span>
                    <span className="toc-text">
                      <small>
                        {chapter.badge} · {chapter.readMinutes}m
                      </small>
                      <strong>{chapter.title}</strong>
                    </span>
                  </button>
                )
              })
            )}
          </nav>
        </aside>

        <motion.article
          key={activeChapter.id}
          className="handbook-reader"
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.18, ease: 'easeOut' }}
        >
          <header className="handbook-chapter-header">
            <div className="handbook-chapter-meta">
              <span className="eyebrow">
                CHAPTER {activeChapter.number} · {activeChapter.badge}
              </span>
              <span className="read-time-pill">~{activeChapter.readMinutes} min read</span>
            </div>
            <h2>{activeChapter.title}</h2>
            <p className="handbook-chapter-subtitle">{activeChapter.subtitle}</p>
          </header>

          <div className="handbook-intro-pair">
            <section className="handbook-problem-card" aria-label="Real-world problem">
              <span className="eyebrow">WHY THIS EXISTS (THE PROBLEM)</span>
              <p>{activeChapter.realWorldProblem}</p>
            </section>
            <section className="handbook-analogy-box" aria-label="Plain-English analogy">
              <span className="eyebrow">PLAIN-ENGLISH INTUITION</span>
              <p>{activeChapter.analogy}</p>
            </section>
          </div>

          <section className="handbook-section-card" aria-label="Key Terms Glossary">
            <div className="handbook-card-kicker">
              <span className="eyebrow">BEGINNER GLOSSARY</span>
              <h3>Key Terms Used in This Chapter</h3>
            </div>
            <div className="handbook-glossary-grid">
              {activeChapter.glossary.map((item) => (
                <div key={item.term} className="handbook-glossary-item">
                  <strong>{item.term}</strong>
                  <p>{item.meaning}</p>
                </div>
              ))}
            </div>
          </section>

          <section className="handbook-section-card" aria-label="How It Works Step by Step">
            <div className="handbook-card-kicker">
              <span className="eyebrow">EXECUTION WALKTHROUGH</span>
              <h3>How It Works Step-by-Step</h3>
            </div>
            <ol className="handbook-steps-timeline">
              {activeChapter.steps.map((step, idx) => (
                <li key={step.title} className="handbook-step-row">
                  <span className="handbook-step-index">{idx + 1}</span>
                  <div className="handbook-step-body">
                    <div className="handbook-step-head">
                      <strong>{step.title}</strong>
                      {step.artifact && <code className="file-chip">{step.artifact}</code>}
                    </div>
                    <p>{step.detail}</p>
                  </div>
                </li>
              ))}
            </ol>
          </section>

          {activeChapter.sections.map((section) => (
            <section key={section.heading} className="handbook-section-card">
              <h3>{section.heading}</h3>
              <p className="handbook-section-summary">{section.summary}</p>
              <div className="handbook-bullet-grid">
                {section.bullets.map((bullet) => (
                  <div key={bullet.label} className="handbook-bullet-item">
                    <h4>{bullet.label}</h4>
                    <p>{bullet.detail}</p>
                    {bullet.files && bullet.files.length > 0 && (
                      <div className="file-chip-row">
                        {bullet.files.map((filePath) => (
                          <code key={filePath} className="file-chip">
                            {filePath}
                          </code>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </section>
          ))}

          {activeChapter.includesCredentials && (
            <RoleCredentialsSection
              demoAccountsSeeded={health?.demo_accounts_seeded}
              onTryCredentials={onTryCredentials}
            />
          )}

          {activeChapter.diagramIds?.map((diagramId) => {
            const diagram = HANDBOOK_DIAGRAMS[diagramId]
            if (!diagram) return null
            return <MermaidDiagram key={diagram.id} diagram={diagram} />
          })}

          {activeChapter.includesProjectMap && <ProjectMapExplorer />}

          {activeChapter.comparisonTable && (
            <section className="handbook-section-card" aria-label="Comparison and reference table">
              <div className="handbook-card-kicker">
                <span className="eyebrow">REFERENCE &amp; TRADEOFFS</span>
                <h3>{activeChapter.comparisonTable.caption}</h3>
              </div>
              <div className="handbook-table-scroll">
                <table className="handbook-rbac-table">
                  <thead>
                    <tr>
                      {activeChapter.comparisonTable.columns.map((col) => (
                        <th key={col}>{col}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {activeChapter.comparisonTable.rows.map((row) => (
                      <tr key={row.join('|')}>
                        {row.map((cell, colIdx) => (
                          <td key={`${colIdx}-${cell}`} className={colIdx === 0 ? 'ref-lead' : ''}>
                            {cell}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          <section className="handbook-example-card" aria-label="Worked Example">
            <div className="handbook-example-head">
              <div>
                <span className="eyebrow">CONCRETE WORKED EXAMPLE</span>
                <h3>{activeChapter.workedExample.title}</h3>
              </div>
              <button
                type="button"
                className="secondary-btn"
                onClick={() =>
                  void handleCopyExample(activeChapter.id, activeChapter.workedExample.snippet)
                }
              >
                {copiedExampleId === activeChapter.id ? 'Copied Example' : 'Copy Example'}
              </button>
            </div>
            <p className="handbook-section-summary">{activeChapter.workedExample.explanation}</p>
            <pre className="handbook-code-block">{activeChapter.workedExample.snippet}</pre>
          </section>

          <section className="handbook-tryit-card" aria-label="Try It Yourself">
            <span className="eyebrow">HANDS-ON MINI LAB</span>
            <h3>{activeChapter.tryIt.title}</h3>
            <ol className="handbook-tryit-list">
              {activeChapter.tryIt.actions.map((action) => (
                <li key={action}>{action}</li>
              ))}
            </ol>
          </section>

          <section className="handbook-takeaways-card" aria-label="Key takeaways">
            <span className="eyebrow">CHAPTER TAKEAWAYS</span>
            <ul>
              {activeChapter.takeaways.map((tip) => (
                <li key={tip}>{tip}</li>
              ))}
            </ul>
          </section>

          <footer className="handbook-pager">
            <div>
              {prevChapter && (
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={() => selectChapter(prevChapter.id)}
                >
                  ← {prevChapter.number}. {prevChapter.title}
                </button>
              )}
            </div>
            <div>
              {nextChapter && (
                <button
                  type="button"
                  className="run-button"
                  onClick={() => selectChapter(nextChapter.id)}
                >
                  Next: {nextChapter.number}. {nextChapter.title} →
                </button>
              )}
            </div>
          </footer>

          <section className="handbook-license-footer">
            <strong>{CREATOR_RECOGNITION.name}</strong> — {CREATOR_RECOGNITION.licenseSummary}
          </section>
        </motion.article>
      </div>
    </div>
  )
}
