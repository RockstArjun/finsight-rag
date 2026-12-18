import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import type { Role } from '../../../shared/api/types'
import { useSound } from '../../../shared/sound/useSound'
import {
  API_KEY_LIFECYCLE_STEPS,
  RBAC_ENDPOINTS,
  ROLE_PERMISSIONS,
  checkRbacDecision,
  simulateTenantSearch,
} from '../enterpriseSim'

type EnterpriseLabTab = 'rbac' | 'isolation' | 'keyhash'

const ROLES: { role: Role; label: string }[] = [
  { role: 'viewer', label: 'Viewer (Read-Only)' },
  { role: 'analyst', label: 'Analyst (Chat & Agents)' },
  { role: 'admin', label: 'Admin (Full Governance)' },
]

export function EnterpriseLabSandbox() {
  const [tab, setTab] = useState<EnterpriseLabTab>('rbac')
  const [selectedRole, setSelectedRole] = useState<Role>('viewer')
  const [selectedOrg, setSelectedOrg] = useState<'acme' | 'northstar'>('acme')
  const [keyStepIndex, setKeyStepIndex] = useState(0)
  const { playClick } = useSound()

  const grantedCount = ROLE_PERMISSIONS[selectedRole].length
  const isolation = useMemo(() => simulateTenantSearch(selectedOrg), [selectedOrg])
  const currentKeyStep = API_KEY_LIFECYCLE_STEPS[keyStepIndex]

  return (
    <motion.div
      className="lab-sandbox-body"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, ease: 'easeOut' }}
    >
      <div className="lab-tab-row" role="tablist" aria-label="Enterprise security lab tabs">
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'rbac'}
          className={`facet-pill ${tab === 'rbac' ? 'active' : ''}`}
          onClick={() => {
            playClick()
            setTab('rbac')
          }}
        >
          RBAC Permission Tester
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'isolation'}
          className={`facet-pill ${tab === 'isolation' ? 'active' : ''}`}
          onClick={() => {
            playClick()
            setTab('isolation')
          }}
        >
          Tenant Isolation Demo
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'keyhash'}
          className={`facet-pill ${tab === 'keyhash' ? 'active' : ''}`}
          onClick={() => {
            playClick()
            setTab('keyhash')
          }}
        >
          Key Hashing &amp; Rotation
        </button>
      </div>

      {tab === 'rbac' && (
        <div className="rbac-tester-panel">
          <div className="playground-toolbar">
            <div
              className="playground-presets"
              role="group"
              aria-label="Test RBAC role permissions"
            >
              {ROLES.map((item) => (
                <button
                  key={item.role}
                  type="button"
                  className={`facet-pill ${selectedRole === item.role ? 'active' : ''}`}
                  aria-pressed={selectedRole === item.role}
                  onClick={() => {
                    playClick()
                    setSelectedRole(item.role)
                  }}
                >
                  {item.label}
                </button>
              ))}
            </div>
            <span className="snapshot-chip" data-testid="rbac-granted-count">
              {grantedCount} / {RBAC_ENDPOINTS.length} scopes granted
            </span>
          </div>

          <div className="rbac-endpoint-grid" aria-label="16-scope RBAC endpoint enforcement">
            {RBAC_ENDPOINTS.map((rule) => {
              const decision = checkRbacDecision(selectedRole, rule.permission)
              return (
                <div
                  className={`rbac-row ${decision.allowed ? 'allow' : 'deny'}`}
                  key={rule.permission}
                >
                  <div className="rbac-endpoint-meta">
                    <div className="rbac-method-path">
                      <span className={`method-badge method-${rule.method.toLowerCase()}`}>
                        {rule.method}
                      </span>
                      <code>{rule.path}</code>
                    </div>
                    <small>
                      {rule.permission} · {rule.summary}
                    </small>
                  </div>
                  <span className={`http-badge ${decision.allowed ? 'allow' : 'deny'}`}>
                    {decision.statusCode} {decision.allowed ? 'ALLOWED' : 'FORBIDDEN'}
                  </span>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {tab === 'isolation' && (
        <div className="tenant-isolation-panel">
          <div className="playground-toolbar">
            <div
              className="playground-presets"
              role="group"
              aria-label="Select caller organization"
            >
              <button
                type="button"
                className={`facet-pill ${selectedOrg === 'acme' ? 'active' : ''}`}
                aria-pressed={selectedOrg === 'acme'}
                onClick={() => {
                  playClick()
                  setSelectedOrg('acme')
                }}
              >
                Acme Capital (org=acme)
              </button>
              <button
                type="button"
                className={`facet-pill ${selectedOrg === 'northstar' ? 'active' : ''}`}
                aria-pressed={selectedOrg === 'northstar'}
                onClick={() => {
                  playClick()
                  setSelectedOrg('northstar')
                }}
              >
                Northstar Research (org=northstar)
              </button>
            </div>
            <span className="snapshot-chip">{isolation.filterRule}</span>
          </div>

          <div className="tenant-split-grid">
            <div className="tenant-col visible" aria-label="Chunks returned to caller">
              <div className="panel-label">
                <span>ALLOWED ({isolation.visibleChunks.length})</span> RETURNED TO{' '}
                {isolation.orgName.toUpperCase()}
              </div>
              {isolation.visibleChunks.map((chunk) => (
                <div className="tenant-chunk-card" key={chunk.chunkId}>
                  <div className="tenant-chunk-head">
                    <b>{chunk.title}</b>
                    <span className="citation-chip verified">{chunk.visibility}</span>
                  </div>
                  <p>{chunk.snippet}</p>
                </div>
              ))}
            </div>

            <div className="tenant-col blocked" aria-label="Chunks blocked at index boundary">
              <div className="panel-label">
                <span>BLOCKED ({isolation.blockedChunks.length})</span> ISOLATED OTHER-TENANT CHUNKS
              </div>
              {isolation.blockedChunks.map((chunk) => (
                <div className="tenant-chunk-card" key={chunk.chunkId}>
                  <div className="tenant-chunk-head">
                    <b>{chunk.title}</b>
                    <span className="citation-chip unverified">Blocked</span>
                  </div>
                  <p>{chunk.snippet}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === 'keyhash' && (
        <div className="key-lifecycle-panel">
          <div className="key-stepper-grid" role="group" aria-label="API key hashing steps">
            {API_KEY_LIFECYCLE_STEPS.map((item, idx) => (
              <button
                key={item.step}
                type="button"
                className={`state-node ${keyStepIndex === idx ? 'active' : ''}`}
                aria-pressed={keyStepIndex === idx}
                onClick={() => {
                  playClick()
                  setKeyStepIndex(idx)
                }}
              >
                <small>STEP {String(item.step).padStart(2, '0')}</small>
                <b>{item.title}</b>
              </button>
            ))}
          </div>

          <div className="agent-step-readout">
            <div className="agent-step-head">
              <b>{currentKeyStep.title}</b>
              <span className="snapshot-chip">{currentKeyStep.securityRule}</span>
            </div>
            <p>{currentKeyStep.summary}</p>
            <div className="redaction-split">
              <div className="redaction-pane">
                <div className="panel-label">
                  <span>POSTGRESQL ROW (`api_keys`)</span>
                </div>
                <code>{currentKeyStep.storedInDb}</code>
              </div>
              <div className="redaction-pane sanitized">
                <div className="panel-label">
                  <span>CALLER / UI VIEW</span>
                </div>
                <code>{currentKeyStep.clientView}</code>
              </div>
            </div>
          </div>
        </div>
      )}
    </motion.div>
  )
}
