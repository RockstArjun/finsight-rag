# Data Model: Spec 012 Simulators

## 1. Observability Lab (`web/src/features/observability/observabilitySim.ts`)
- `CitationValidationResult`: `{ validIds: string[]; unknownIds: string[]; evidenceCount: number; coverage: number }`
- `RedactionPreviewResult`: `{ cleaned: Record<string, unknown>; strippedKeys: string[] }`
- `WaterfallSpanItem`: `{ span_id: string; name: string; kind: string; status: string; duration_ms: number; started_at: number; ended_at: number; attributes: Record<string, unknown> }`

## 2. Enterprise Security Lab (`web/src/features/admin/enterpriseSim.ts`)
- `RbacEndpointRule`: `{ permission: string; method: 'GET' | 'POST' | 'DELETE'; path: string; area: string; summary: string }`
- `RbacDecision`: `{ allowed: boolean; statusCode: 200 | 403; reason: string }`
- `TenantSampleChunk`: `{ chunkId: string; ownerOrg: string | null; title: string; snippet: string; visibility: 'Public SEC' | 'Private Org' }`
- `TenantIsolationResult`: `{ orgSlug: string; orgName: string; filterRule: string; visibleChunks: TenantSampleChunk[]; blockedChunks: TenantSampleChunk[] }`
