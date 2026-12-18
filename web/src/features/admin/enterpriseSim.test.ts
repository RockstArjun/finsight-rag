import { describe, expect, it } from 'vitest'
import {
  RBAC_ENDPOINTS,
  ROLE_PERMISSIONS,
  checkRbacDecision,
  simulateTenantSearch,
} from './enterpriseSim'

describe('enterpriseSim RBAC & tenant isolation parity', () => {
  it('matches security.py ROLE_PERMISSIONS scope counts exactly', () => {
    expect(RBAC_ENDPOINTS).toHaveLength(16)
    expect(ROLE_PERMISSIONS.viewer).toHaveLength(5)
    expect(ROLE_PERMISSIONS.analyst).toHaveLength(10)
    expect(ROLE_PERMISSIONS.admin).toHaveLength(16)

    expect(checkRbacDecision('viewer', 'retrieval:read')).toMatchObject({
      allowed: true,
      statusCode: 200,
    })
    expect(checkRbacDecision('viewer', 'gateway:chat')).toMatchObject({
      allowed: false,
      statusCode: 403,
    })
    expect(checkRbacDecision('analyst', 'admin:keys')).toMatchObject({
      allowed: false,
      statusCode: 403,
    })
    expect(checkRbacDecision('admin', 'admin:keys')).toMatchObject({
      allowed: true,
      statusCode: 200,
    })
  })

  it('enforces fail-closed tenant isolation across acme and northstar', () => {
    const acme = simulateTenantSearch('acme')
    expect(acme.visibleChunks.map((c) => c.ownerOrg)).not.toContain('northstar')
    expect(acme.blockedChunks.every((c) => c.ownerOrg === 'northstar')).toBe(true)

    const northstar = simulateTenantSearch('northstar')
    expect(northstar.visibleChunks.map((c) => c.ownerOrg)).not.toContain('acme')
    expect(northstar.blockedChunks.every((c) => c.ownerOrg === 'acme')).toBe(true)
  })
})
