import { motion } from 'framer-motion'
import { useMemo, useState } from 'react'
import { useSound } from '../../../shared/sound/useSound'
import {
  RBAC_PERMISSION_MATRIX,
  STARTER_ACCOUNTS,
  type RbacPermissionRow,
  type StarterAccountCard,
} from '../handbookData'

type PermissionFilter = 'All' | RbacPermissionRow['category']
const CATEGORIES: PermissionFilter[] = [
  'All',
  'Retrieval & Eval',
  'AI & Agents',
  'Observability',
  'Admin & Security',
]

export function RoleCredentialsSection({
  demoAccountsSeeded,
  onTryCredentials,
}: {
  demoAccountsSeeded?: boolean
  onTryCredentials?: (account: StarterAccountCard) => void
}) {
  const { playClick, playSuccess } = useSound()
  const [copiedId, setCopiedId] = useState<string | null>(null)
  const [category, setCategory] = useState<PermissionFilter>('All')

  const filteredPermissions = useMemo(() => {
    if (category === 'All') return RBAC_PERMISSION_MATRIX
    return RBAC_PERMISSION_MATRIX.filter((row) => row.category === category)
  }, [category])

  async function copyValue(token: string, value: string) {
    try {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        await navigator.clipboard.writeText(value)
      }
      setCopiedId(token)
      playSuccess()
      window.setTimeout(() => setCopiedId((prev) => (prev === token ? null : prev)), 1800)
    } catch {
      playClick()
    }
  }

  return (
    <div className="handbook-roles-section">
      <div className="handbook-seed-status">
        <span className={`seed-pill ${demoAccountsSeeded ? 'seeded' : ''}`}>
          {demoAccountsSeeded
            ? 'Live backend confirmed: demo_accounts_seeded = true'
            : 'Auto-seeds on backend startup whenever PostgreSQL is configured (dev mode)'}
        </span>
      </div>

      <div className="handbook-role-grid">
        {STARTER_ACCOUNTS.map((account, idx) => (
          <motion.article
            key={account.id}
            className="handbook-role-card"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.16, delay: idx * 0.04, ease: 'easeOut' }}
          >
            <div className="handbook-role-head">
              <span className={`role-badge role-${account.role}`}>
                {account.role.toUpperCase()}
              </span>
              <span className="org-badge">
                {account.orgName} ({account.orgSlug})
              </span>
            </div>
            <h3>{account.headline}</h3>

            <div className="credential-rows">
              <div className="credential-row">
                <span className="cred-label">Email</span>
                <code className="cred-value">{account.email}</code>
                <button
                  type="button"
                  className="mini-copy-btn"
                  onClick={() => void copyValue(`${account.id}-email`, account.email)}
                >
                  {copiedId === `${account.id}-email` ? 'Copied' : 'Copy'}
                </button>
              </div>
              <div className="credential-row">
                <span className="cred-label">Password</span>
                <code className="cred-value">{account.password}</code>
                <button
                  type="button"
                  className="mini-copy-btn"
                  onClick={() => void copyValue(`${account.id}-pw`, account.password)}
                >
                  {copiedId === `${account.id}-pw` ? 'Copied' : 'Copy'}
                </button>
              </div>
            </div>

            <div className="role-scope-lists">
              <div className="role-can">
                <strong>Allowed:</strong>
                <ul>
                  {account.canDo.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="role-cannot">
                <strong>Blocked boundary:</strong>
                <ul>
                  {account.cannotDo.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>

            {onTryCredentials && (
              <button
                type="button"
                className="run-button role-try-btn"
                onClick={() => {
                  playClick()
                  onTryCredentials(account)
                }}
              >
                Use this role → Sign In
              </button>
            )}
          </motion.article>
        ))}
      </div>

      <section className="handbook-rbac-card" aria-label="16-Permission RBAC Matrix">
        <div className="handbook-rbac-head">
          <div>
            <span className="eyebrow">SERVER-ENFORCED ACCESS CONTROL</span>
            <h3>16-Permission RBAC Matrix</h3>
          </div>
          <div className="rbac-filter-pills" role="group" aria-label="Filter RBAC permissions">
            {CATEGORIES.map((item) => (
              <button
                key={item}
                type="button"
                className={`mode-btn ${category === item ? 'selected' : ''}`}
                onClick={() => {
                  playClick()
                  setCategory(item)
                }}
              >
                {item}
              </button>
            ))}
          </div>
        </div>

        <div className="handbook-table-scroll">
          <table className="handbook-rbac-table">
            <thead>
              <tr>
                <th>Permission Scope</th>
                <th>Category</th>
                <th>What It Controls</th>
                <th>viewer</th>
                <th>analyst</th>
                <th>admin</th>
              </tr>
            </thead>
            <tbody>
              {filteredPermissions.map((row) => (
                <tr key={row.scope}>
                  <td>
                    <code>{row.scope}</code>
                  </td>
                  <td>{row.category}</td>
                  <td>{row.description}</td>
                  <td className={row.viewer ? 'perm-yes' : 'perm-no'}>
                    {row.viewer ? 'Yes' : '403'}
                  </td>
                  <td className={row.analyst ? 'perm-yes' : 'perm-no'}>
                    {row.analyst ? 'Yes' : '403'}
                  </td>
                  <td className={row.admin ? 'perm-yes' : 'perm-no'}>
                    {row.admin ? 'Yes' : '403'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
