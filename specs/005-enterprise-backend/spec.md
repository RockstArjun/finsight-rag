# Feature Specification: Enterprise Backend (Auth, RBAC, Tenant Isolation, Quotas & Audit)

**Feature Branch**: `codex/module-4-enterprise-backend`  
**Created**: 2026-12-18  
**Status**: Draft  
**Input**: User description: "Implement Module 4 — Enterprise Backend: organization, user, role, API key, document ownership, tenant isolation across public SEC filings and private documents/runs/citations, daily usage quotas, key rotation/revocation, transactional deletion/retention, sanitized audit log, and React sign-in / Workspace Admin UI."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Organization & User Authentication (Priority: P1)

As an analyst or organization administrator, I can sign in to my organization's workbench with email and password, and issue programmatic credentials (API keys) for automation, while any unauthenticated, expired, or revoked credential is rejected before reaching research capabilities.

**Why this priority**: Every multi-tenant guarantee depends on knowing which user and organization initiated a request. Without fail-closed authentication, roles, tenant boundaries, quotas, and audit records cannot be trusted.

**Independent Test**: Can be fully tested by signing in with valid credentials to obtain a session token, rejecting invalid passwords or disabled accounts, creating an API key whose secret is shown once, authenticating a research request with that key, and confirming unauthenticated or revoked requests fail closed.

**Acceptance Scenarios**:

1. **Given** an active user belonging to an organization, **When** they submit valid email and password credentials, **Then** the system authenticates them, returns their identity, organization, and role, and grants a time-bounded session credential.
2. **Given** an authenticated administrator, **When** they create an API key for their organization, **Then** the full key secret is returned once at creation time, only a non-reversible digest and display prefix are retained, and subsequent requests using that key resolve to the owning organization and key role.
3. **Given** a missing, malformed, expired, or revoked session credential or API key, **When** a caller requests any protected research, chat, agent, evaluation, document, or administrative capability, **Then** the request is denied immediately without leaking internal error details or falling back to a default tenant.

---

### User Story 2 — Role-Based Access Control (Priority: P1)

As an organization administrator, I can assign each member and API key a role (`viewer`, `analyst`, or `admin`) so read-only reviewers, active researchers, and workspace administrators have strictly enforced least-privilege permissions.

**Why this priority**: Organizations separate read-only stakeholders from analysts running models and administrators managing keys, documents, and quotas.

**Independent Test**: Can be fully tested by exercising every protected capability with each of the three roles (`viewer`, `analyst`, `admin`) and verifying the allowed/denied matrix matches policy.

**Acceptance Scenarios**:

1. **Given** a user or key with the `viewer` role, **When** they search filings, inspect their organization's private documents, view completed agent runs, or read evaluation status/reports, **Then** access succeeds; **When** they attempt to run AI chat, start or cancel an agent run, upload or delete private documents, submit evaluation judgments, manage keys, or view the organization audit log, **Then** access is denied with an authorization failure.
2. **Given** a user or key with the `analyst` role, **When** they run retrieval, AI chat, agent runs, evaluation reviews, or upload private documents for their organization, **Then** access succeeds; **When** they attempt to delete organization documents, manage API keys, adjust quotas, purge run history, or read organization audit events, **Then** access is denied.
3. **Given** a user or key with the `admin` role, **When** they perform any analyst action or manage users' organization API keys, delete private documents, update retention/quotas, or inspect organization audit logs, **Then** access succeeds strictly within their own organization.

---

### User Story 3 — Multi-Tenant Isolation Across Shared Public Filings, Private Documents & Agent Runs (Priority: P1)

As an organization using FinSight, my analysts can research the shared public SEC filing corpus alongside our organization's private uploaded documents, while another organization's private documents, retrieval passages, citations, and agent runs remain completely invisible and inaccessible to us.

**Why this priority**: Tenant data leakage is the primary security risk in a multi-organization financial research platform.

**Independent Test**: Can be fully tested with two organizations (Org A and Org B), uploading private documents and running agent workflows in each, then verifying searches, citations, run lookups, cancellations, and deletions never return or affect the other organization's private data while both can still read public SEC filings.

**Acceptance Scenarios**:

1. **Given** Organization A uploads a private document and Organization B uploads a different private document, **When** an analyst in Organization A runs dense, keyword, hybrid, or reranked retrieval (or AI chat or an agent workflow), **Then** results can include shared public SEC filings and Organization A's private passages, and never include any passage or citation belonging to Organization B.
2. **Given** an agent run or private document created by Organization A, **When** any user or admin in Organization B attempts to view, search, cancel, or delete it by identifier, **Then** the request is denied as not found so cross-tenant resource identifiers cannot be enumerated.
3. **Given** a private document is deleted by an Organization A administrator, **When** Organization A analysts search immediately afterward, **Then** passages and citations from that deleted document no longer appear.

---

### User Story 4 — Daily Quotas, Key Rotation & Transactional Deletion/Retention (Priority: P2)

As an organization administrator, I can rely on per-organization daily usage limits, rotate or revoke API keys immediately, and delete private documents or purge expired agent runs cleanly without leaving orphaned records or partial state.

**Why this priority**: Bounded usage prevents runaway model/retrieval spend across tenants, and clean key lifecycle and deletion controls are essential for operational hygiene.

**Independent Test**: Can be fully tested by exhausting a small organization quota and verifying the next request is rejected, rotating/revoking an API key and verifying immediate invalidation of the old secret, and deleting a document or purging old runs under simulated failure to confirm atomic rollback.

**Acceptance Scenarios**:

1. **Given** an organization has reached its configured daily quota for retrieval, AI chat, or agent runs, **When** a member submits another request of that type (except replaying an already-completed idempotent agent run key), **Then** the request is rejected with a quota-exceeded response and usage does not exceed the limit even under concurrent requests.
2. **Given** an active API key, **When** an admin rotates it, **Then** the previous key secret stops working immediately, a new secret is issued once, and the replacement key continues operating under the specified role; **When** an admin revokes a key, **Then** it stops working immediately.
3. **Given** an organization admin deletes a private document or purges expired agent runs older than the retention window, **When** the operation completes, **Then** the document metadata and all indexed passages are removed consistently, or if a step fails, the record remains cleanly recoverable without silent partial corruption.

---

### User Story 5 — Sanitized Audit Trail & Workbench Login / Admin Experience (Priority: P2)

As an organization administrator or analyst, I can sign in cleanly in the web workbench, see my active organization and role, and—when authorized as an admin—manage API keys, private documents, daily quota usage, and a sanitized audit log that never exposes passwords, key secrets, or raw sensitive filing/prompt contents.

**Why this priority**: Makes tenant security observable and usable end-to-end without requiring direct database or command-line inspection.

**Independent Test**: Can be fully tested in the workbench UI and API by signing in, verifying unauthenticated sessions see the sign-in screen, inspecting admin-only access to the Workspace Admin view, performing key/document/research actions, and verifying audit entries capture actor, org, action, outcome, and target IDs without secret material.

**Acceptance Scenarios**:

1. **Given** an unauthenticated visitor opens the web workbench when authentication is enabled, **When** the application loads, **Then** they are presented with a sign-in view and cannot access research tabs until authenticated.
2. **Given** an authenticated `admin` opens the Workspace Admin section, **When** they create/revoke a key, upload/delete a private document, or trigger a retention purge, **Then** updated quotas, key prefixes, documents, and corresponding audit events appear in the UI.
3. **Given** authentication failures, denied RBAC checks, quota rejections, key lifecycle events, document uploads/deletions, and research/agent runs occur, **When** an admin inspects the organization's audit log, **Then** each event records timestamp, organization, actor, action, outcome, and safe metadata, and contains zero plaintext credentials, API keys, prompt text, or private document text.

---

### Edge Cases

- **Unconfigured or unreachable security store when auth is enabled**: The service must fail closed (`503` / `401`) and never silently fall back to anonymous or default-organization access.
- **Idempotency keys across tenants**: Two different organizations using the exact same `Idempotency-Key` value for an agent run must not collide or leak each other's run state.
- **Disabled organization or deactivated user**: Disabling an organization or user immediately rejects existing session tokens and API keys issued for that principal.
- **Self-lockout / last-admin guard**: The system prevents an admin from deleting or deactivating the final active admin in an organization via admin management actions, and prevents revoking an API key belonging to another organization.
- **Ambiguous or missing filter attempts**: A caller manually passing a `tenant_id` filter for another organization cannot override server-derived tenant scoping; server context always overrides client-supplied scope filters.
- **Empty or invalid private document uploads**: Unsupported formats, empty files, or oversized payloads fail validation before writing indexes or deducting successful document storage.
- **Single-user local development compatibility**: Operators running locally without multi-tenant auth explicitly enabled can still run the documented offline unit suite and opt into full enforcement via configuration, with health status explicitly reporting whether enterprise auth is active or disabled.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST model **Organizations**, **Users**, **Roles** (`viewer`, `analyst`, `admin`), **API Keys**, **Documents** (distinguishing shared public filings from organization-owned private documents), **Daily Quotas / Usage**, and **Audit Events**.
- **FR-002**: System MUST support email/password authentication issuing short-lived signed session tokens and revocable/rotatable organization API keys, validating credentials on every protected request when authentication is enabled.
- **FR-003**: System MUST store only salted, slow one-way password hashes and cryptographic digests of API keys (plus a non-secret prefix and last-4/label metadata), returning the raw API key secret strictly once at creation or rotation time.
- **FR-004**: System MUST enforce the RBAC permission matrix across `viewer`, `analyst`, and `admin` roles on every protected endpoint, returning authorization denial for insufficient roles.
- **FR-005**: System MUST derive organization scope strictly from the authenticated server-side principal and enforce tenant isolation across all retrieval queries (dense, keyword, hybrid, reranked, parent-context expansion), AI gateway chat, citations, private document operations, agent runs (create, poll, cancel, idempotency), and audit logs.
- **FR-006**: Retrieval queries MUST return only passages where visibility is public (shared SEC corpus) OR ownership matches the caller's organization, never exposing another organization's private chunks or citations.
- **FR-007**: Cross-tenant resource lookups (agent runs, private documents, API keys) MUST fail closed with a non-enumerating not-found/denied response so existence in another tenant cannot be inferred.
- **FR-008**: System MUST enforce per-organization daily usage quotas for retrieval searches, AI gateway chats, and agent runs atomically so concurrent requests cannot bypass limits, returning an explicit quota-exceeded status when exhausted.
- **FR-009**: System MUST support immediate API key revocation and atomic key rotation (revoking the prior key and issuing a replacement key).
- **FR-010**: System MUST support organization-scoped private document upload (chunked and indexed into the retrieval stores with tenant ownership) and transactional deletion (removing indexed passages and marking/removing the ownership record consistently).
- **FR-011**: System MUST support configurable agent-run retention purging per organization, removing expired terminal runs within the caller's organization while preserving non-terminal runs and other organizations' records.
- **FR-012**: System MUST record structured, organization-scoped audit events for authentication successes/failures, authorization denials, quota rejections, key lifecycle changes, private document uploads/deletions, retention purges, and research/agent actions without logging credentials, secrets, raw prompts, or document text.
- **FR-013**: Web workbench MUST provide a sign-in experience when authentication is enabled, display the active organization and role, handle session expiration cleanly, and provide an admin-only Workspace Admin view for API keys, private documents, quotas, and audit logs.

### Key Entities

- **Organization**: A tenant workspace with unique slug/name, active status, daily quota limits (`retrieval`, `chat`, `agent_run`), and retention window (`agent_run_retention_days`).
- **User**: An individual principal belonging to an organization with normalized email, salted password hash, role (`viewer` | `analyst` | `admin`), active status, and timestamps.
- **API Key**: A programmatic credential scoped to an organization (and optional creator user) with a short display prefix, cryptographic hash, assigned role (`viewer` | `analyst` | `admin`), optional expiry, last-used timestamp, and revocation timestamp.
- **Document**: Ownership and lifecycle record for an ingested source, distinguishing `public` shared SEC filings from `private` tenant-owned uploads (`org_id`, filename, checksum, chunk count, lifecycle status).
- **Quota Usage**: Per-organization, per-day, per-capability (`retrieval`, `chat`, `agent_run`) counter updated atomically on consumption.
- **Audit Event**: Immutable, organization-scoped record capturing `event_id`, `org_id`, `actor_type`, `actor_id`, `action`, `resource_type`, `resource_id`, `outcome` (`allowed` | `denied` | `failed`), safe metadata, and `created_at`.
- **Agent Run (updated)**: Existing Module 3 run record extended with `org_id`, `user_id`, and organization-scoped idempotency uniqueness.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of cross-tenant access test scenarios (API key management, retrieval search, citation inspection, private document read/delete, agent run read/cancel/idempotency, and audit log access) deny access across organizations without exposing foreign data or resource existence.
- **SC-002**: The RBAC verification suite exercises every protected capability across all three roles (`viewer`, `analyst`, `admin`) plus unauthenticated callers (`100%` endpoint-role matrix coverage) with zero privilege escalations.
- **SC-003**: Concurrent quota boundary tests confirm usage never exceeds the configured daily cap and excess requests receive deterministic quota-exceeded responses.
- **SC-004**: Revoked and rotated API keys fail authentication immediately on the very next request (`0` grace-period bypasses).
- **SC-005**: Audit trail inspection across security and research scenarios verifies `100%` capture of key administrative and research events and `0` occurrences of plaintext passwords, API keys, JWT secrets, or raw document/prompt bodies.
- **SC-006**: All existing offline backend tests, new security/enterprise unit tests, live PostgreSQL integration tests, and frontend tests/lint/typecheck/build pass their configured coverage and quality gates.

## Assumptions

- Local single-developer mode without enterprise auth explicitly enabled can remain selectable via configuration (`AUTH_ENABLED=false`) so existing local workflows and unit tests remain frictionless, while `AUTH_ENABLED=true` enforces full authentication across all protected endpoints and UI routes.
- All enterprise metadata, quotas, audit logs, and run records live in the single `finsight` PostgreSQL database (no second database created; opt-in live tests isolate into `*_test` tables as established in Module 3).
- Public SEC filings already indexed in the active snapshot remain readable as shared `public` corpus evidence to any authenticated organization without requiring re-ingestion; private organization uploads carry explicit `tenant_id` and `visibility="private"` metadata in both dense and sparse indexes.
- Single-organization per user for Module 4 (a user belongs to one organization); cross-organization user memberships can be added later if needed without breaking tenant isolation.
