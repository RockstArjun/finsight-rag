import { AnimatePresence, motion } from 'framer-motion'
import { useLearnMode } from '../learn/useLearnMode'

export type CodeReference = {
  label: string
  path: string
}

const GITHUB_BLOB_BASE = 'https://github.com/RockstArjun/finsight-rag/blob/main/'

export function LearnBanner({
  conceptTag,
  title,
  summary,
  takeaways,
  codeRefs,
}: {
  conceptTag: string
  title: string
  summary: string
  takeaways: string[]
  codeRefs: CodeReference[]
}) {
  const { learnMode } = useLearnMode()

  return (
    <AnimatePresence initial={false}>
      {learnMode && (
        <motion.aside
          key={title}
          className="learn-banner"
          aria-label={`${title} concept guide`}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -6 }}
          transition={{ duration: 0.2, ease: 'easeOut' }}
        >
          <div className="learn-banner-head">
            <span className="learn-pill">{conceptTag} · HOW IT WORKS</span>
            <div className="learn-code-refs">
              {codeRefs.map((ref) => (
                <a
                  key={ref.path}
                  className="learn-code-link"
                  href={`${GITHUB_BLOB_BASE}${ref.path}`}
                  target="_blank"
                  rel="noreferrer"
                >
                  {ref.label} ↗
                </a>
              ))}
            </div>
          </div>
          <h2>{title}</h2>
          <p className="learn-summary">{summary}</p>
          <ul className="learn-takeaways">
            {takeaways.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </motion.aside>
      )}
    </AnimatePresence>
  )
}
