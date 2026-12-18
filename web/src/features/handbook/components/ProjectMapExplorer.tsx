import { motion } from 'framer-motion'
import { useMemo, useState } from 'react'
import { useSound } from '../../../shared/sound/useSound'
import { PROJECT_FOLDER_MAP, type ProjectFolderCategory } from '../handbookData'

const FOLDER_CATEGORIES: ProjectFolderCategory[] = [
  'All',
  'Backend',
  'Frontend',
  'Spec Kit',
  'Infra & Ops',
  'Tests & Docs',
]

export function ProjectMapExplorer() {
  const { playClick } = useSound()
  const [category, setCategory] = useState<ProjectFolderCategory>('All')
  const [selectedPath, setSelectedPath] = useState<string>(PROJECT_FOLDER_MAP[0]?.path ?? '')

  const visibleFolders = useMemo(() => {
    if (category === 'All') return PROJECT_FOLDER_MAP
    return PROJECT_FOLDER_MAP.filter((node) => node.category === category)
  }, [category])

  const activeNode =
    visibleFolders.find((item) => item.path === selectedPath) ?? visibleFolders[0] ?? null

  return (
    <div className="handbook-map-wrap">
      <div className="handbook-map-filters" role="group" aria-label="Filter project folders">
        {FOLDER_CATEGORIES.map((cat) => (
          <button
            key={cat}
            type="button"
            className={`mode-btn ${category === cat ? 'selected' : ''}`}
            onClick={() => {
              playClick()
              setCategory(cat)
            }}
          >
            {cat}
          </button>
        ))}
      </div>

      <div className="handbook-map-grid">
        <div className="handbook-folder-list" role="list" aria-label="Repository directories">
          {visibleFolders.map((node) => {
            const isSelected = activeNode?.path === node.path
            return (
              <button
                key={node.path}
                type="button"
                className={`handbook-folder-btn ${isSelected ? 'selected' : ''}`}
                onClick={() => {
                  playClick()
                  setSelectedPath(node.path)
                }}
              >
                <span className="folder-path">{node.path}</span>
                <span className="folder-cat">{node.category}</span>
              </button>
            )
          })}
        </div>

        {activeNode && (
          <motion.div
            key={activeNode.path}
            className="handbook-folder-detail"
            initial={{ opacity: 0, x: 6 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.16, ease: 'easeOut' }}
          >
            <span className="eyebrow">{activeNode.category.toUpperCase()} DIRECTORY</span>
            <h3>
              <code>{activeNode.path}</code>
            </h3>
            <p className="folder-purpose">{activeNode.purpose}</p>
            <div className="folder-pattern">
              <strong>Engineering Pattern Taught:</strong>
              <p>{activeNode.patternTaught}</p>
            </div>
            <div className="folder-files">
              <strong>Key Entry Files to Study:</strong>
              <div className="file-chip-row">
                {activeNode.keyFiles.map((file) => (
                  <code key={file} className="file-chip">
                    {file}
                  </code>
                ))}
              </div>
            </div>
          </motion.div>
        )}
      </div>
    </div>
  )
}
