/* Offline RBAC matrix, multi-tenant chunk boundary simulator, and API key hashing lifecycle. */

import type { Role } from '../../shared/api/types'

export type RbacEndpointRule = {
  permission: string
  method: 'GET' | 'POST' | 'DELETE'
  path: string
  area: string
  summary: string
}

export type RbacDecision = {
  allowed: boolean
  statusCode: 200 | 403
  reason: string
}

export type TenantSampleChunk = {
  chunkId: string
  ownerOrg: string | null
  title: string
  snippet: string
  visibility: 'Public SEC' | 'Private Org'
}

export type TenantIsolationResult = {
  orgSlug: 'acme' | 'northstar'
  orgName: string
  filterRule: string
  visibleChunks: TenantSampleChunk[]
  blockedChunks: TenantSampleChunk[]
}

export type KeyLifecycleStep = {
  step: number
  title: string
  summary: string
  storedInDb: string
  clientView: string
  securityRule: string
}

export const ROLE_PERMISSIONS: Record<Role, readonly string[]> = {
  viewer: ['retrieval:read', 'documents:read', 'evaluation:read', 'gateway:read', 'agents:read'],
  analyst: [
    'retrieval:read',
    'documents:read',
    'documents:write',
    'evaluation:read',
    'evaluation:write',
    'gateway:read',
    'gateway:chat',
    'agents:read',
    'agents:write',
    'observability:read',
  ],
  admin: [
    'retrieval:read',
    'documents:read',
    'documents:write',
    'documents:delete',
    'evaluation:read',
    'evaluation:write',
    'gateway:read',
    'gateway:chat',
    'agents:read',
    'agents:write',
    'observability:read',
    'observability:manage',
    'admin:keys',
    'admin:quotas',
    'admin:audit',
    'admin:runs_purge',
  ],
}

export const RBAC_ENDPOINTS: RbacEndpointRule[] = [
  {
    permission: 'retrieval:read',
    method: 'POST',
    path: '/api/v1/retrieval/search',
    area: 'Retrieval',
    summary: 'Search SEC filings + own org private memos',
  },
  {
    permission: 'documents:read',
    method: 'GET',
    path: '/api/v1/admin/documents',
    area: 'Tenant Data',
    summary: 'List tenant private documents',
  },
  {
    permission: 'documents:write',
    method: 'POST',
    path: '/api/v1/admin/documents',
    area: 'Tenant Data',
    summary: 'Chunk & ingest private memo for own org',
  },
  {
    permission: 'documents:delete',
    method: 'DELETE',
    path: '/api/v1/admin/documents/{id}',
    area: 'Tenant Data',
    summary: 'Delete private chunks from Qdrant & BM25',
  },
  {
    permission: 'evaluation:read',
    method: 'GET',
    path: '/api/v1/evaluation/report',
    area: 'Evaluation',
    summary: 'Read benchmark metrics & candidate pools',
  },
  {
    permission: 'evaluation:write',
    method: 'POST',
    path: '/api/v1/evaluation/run',
    area: 'Evaluation',
    summary: 'Grade qrels & run 4-mode benchmarks',
  },
  {
    permission: 'gateway:read',
    method: 'GET',
    path: '/api/v1/gateway/providers',
    area: 'AI Gateway',
    summary: 'Inspect configured provider availability',
  },
  {
    permission: 'gateway:chat',
    method: 'POST',
    path: '/api/v1/gateway/chat/stream',
    area: 'AI Gateway',
    summary: 'Stream grounded LLM chat completions',
  },
  {
    permission: 'agents:read',
    method: 'GET',
    path: '/api/v1/agents/runs/{run_id}',
    area: 'Agent Runtime',
    summary: 'Read bounded workflow state & evidence',
  },
  {
    permission: 'agents:write',
    method: 'POST',
    path: '/api/v1/agents/runs',
    area: 'Agent Runtime',
    summary: 'Start or cancel controlled research workflows',
  },
  {
    permission: 'observability:read',
    method: 'GET',
    path: '/api/v1/observability/traces',
    area: 'Observability',
    summary: 'View sanitized traces & SLA summaries',
  },
  {
    permission: 'observability:manage',
    method: 'POST',
    path: '/api/v1/observability/purge',
    area: 'Observability',
    summary: 'Update alert thresholds & purge telemetry',
  },
  {
    permission: 'admin:keys',
    method: 'POST',
    path: '/api/v1/admin/keys',
    area: 'Governance',
    summary: 'Issue, atomically rotate & revoke API keys',
  },
  {
    permission: 'admin:quotas',
    method: 'POST',
    path: '/api/v1/admin/quotas',
    area: 'Governance',
    summary: 'Modify daily retrieval/chat/agent ceilings',
  },
  {
    permission: 'admin:audit',
    method: 'GET',
    path: '/api/v1/admin/audit',
    area: 'Governance',
    summary: 'Query immutable sanitized security audit log',
  },
  {
    permission: 'admin:runs_purge',
    method: 'POST',
    path: '/api/v1/admin/runs/purge',
    area: 'Governance',
    summary: 'Purge expired agent runs past retention window',
  },
]

export function checkRbacDecision(role: Role, permission: string): RbacDecision {
  const allowed = ROLE_PERMISSIONS[role].includes(permission)
  return allowed
    ? {
        allowed: true,
        statusCode: 200,
        reason: `Role '${role}' grants '${permission}' via ROLE_PERMISSIONS.`,
      }
    : {
        allowed: false,
        statusCode: 403,
        reason: `Fail-closed HTTP 403: role '${role}' lacks '${permission}'.`,
      }
}

export const TENANT_SAMPLE_CHUNKS: TenantSampleChunk[] = [
  {
    chunkId: 'aapl-10k-2024-c0182',
    ownerOrg: null,
    title: 'Apple FY2024 10-K · Net Sales',
    snippet: 'Total net sales were $391,035M vs $383,285M in FY2023 (Public corpus).',
    visibility: 'Public SEC',
  },
  {
    chunkId: 'msft-10k-2024-c0044',
    ownerOrg: null,
    title: 'Microsoft FY2024 10-K · Cloud Segment',
    snippet: 'Intelligent Cloud revenue grew 20% YoY driven by Azure services (Public corpus).',
    visibility: 'Public SEC',
  },
  {
    chunkId: 'acme-priv-doc1-c00',
    ownerOrg: 'acme',
    title: 'Acme Internal Margin Note (org=acme)',
    snippet: 'Confidential Acme Capital IC target gross margin threshold: 48.5%.',
    visibility: 'Private Org',
  },
  {
    chunkId: 'acme-priv-doc2-c01',
    ownerOrg: 'acme',
    title: 'Acme Risk Committee Memo (org=acme)',
    snippet: 'Acme internal position cap on mega-cap semiconductor exposure.',
    visibility: 'Private Org',
  },
  {
    chunkId: 'northstar-priv-doc1-c00',
    ownerOrg: 'northstar',
    title: 'Northstar Deal Memo (org=northstar)',
    snippet: 'Confidential Northstar Research valuation sensitivity for Q1 rebalance.',
    visibility: 'Private Org',
  },
  {
    chunkId: 'northstar-priv-doc2-c01',
    ownerOrg: 'northstar',
    title: 'Northstar Partner Brief (org=northstar)',
    snippet: 'Private Northstar liquidity buffer assumptions for partner accounts.',
    visibility: 'Private Org',
  },
]

export function simulateTenantSearch(orgSlug: 'acme' | 'northstar'): TenantIsolationResult {
  const orgName = orgSlug === 'acme' ? 'Acme Capital' : 'Northstar Research'
  const visibleChunks = TENANT_SAMPLE_CHUNKS.filter(
    (chunk) => chunk.ownerOrg === null || chunk.ownerOrg === orgSlug,
  )
  const blockedChunks = TENANT_SAMPLE_CHUNKS.filter(
    (chunk) => chunk.ownerOrg !== null && chunk.ownerOrg !== orgSlug,
  )
  return {
    orgSlug,
    orgName,
    filterRule: `Qdrant/BM25 server filter: tenant_id IS NULL OR tenant_id = '${orgSlug}'`,
    visibleChunks,
    blockedChunks,
  }
}

export const API_KEY_LIFECYCLE_STEPS: KeyLifecycleStep[] = [
  {
    step: 1,
    title: 'Issue Random Secret (`fs_live_...`)',
    summary:
      'Generate cryptographically random bytes, attach environment prefix (`fs_live_`), and return the plaintext secret ONE TIME to the caller.',
    storedInDb: 'Not yet persisted in plaintext — raw secret exists only in this HTTP response.',
    clientView: 'fs_live_9f4a8b12_demoSecretRevealShownOnce',
    securityRule: 'Plaintext keys are never written to PostgreSQL or audit logs.',
  },
  {
    step: 2,
    title: 'Persist SHA-256 Digest + Short Prefix Only',
    summary:
      'Compute SHA-256 hash in Python (`hash_api_key`) and persist `key_prefix` + `key_hash` in PostgreSQL `api_keys`.',
    storedInDb: 'key_prefix="fs_live_9f4a" | key_hash="sha256:e3b0c44298fc1c149afbf4c8996fb924..."',
    clientView: 'Admin table shows prefix `fs_live_9f4a` only (never secret bytes).',
    securityRule: 'Even a full database snapshot cannot recover usable API credentials.',
  },
  {
    step: 3,
    title: 'Atomic Zero-Downtime Rotation (`/rotate`)',
    summary:
      'Revoke the old key (`revoked_at = NOW()`) AND insert its replacement hash inside one PostgreSQL transaction.',
    storedInDb: 'old_key.revoked_at=2026-12-19T02:10Z | new_key.key_prefix="fs_live_7c1e"',
    clientView: 'New secret `fs_live_7c1e_...` issued while old prefix immediately fails auth.',
    securityRule:
      'Single atomic DB transaction prevents both active overlap loopholes and lockout gaps.',
  },
]
