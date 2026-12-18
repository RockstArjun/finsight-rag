# Feature Specification: AI Observability & Enterprise Security Learning Labs

**Feature Branch**: `feat/011-gateway-and-agent-labs` (completing Spec `012` alongside Spec `011`)  
**Created**: 2026-12-19  
**Status**: In Progress  
**Input**: Complete interactive Learning Labs for the remaining two workspace disciplines—**AI Observability (`/observability`)** and **Enterprise Security & Governance (`/admin`)**—so all 6 core disciplines include hands-on simulators, beginner explanations, Framer Motion animations, and Web Audio feedback.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Citation Validator & PII Redaction Sandbox (`P1`)
Learners visiting **AI observability** (`/observability`) can test FinSight's deterministic citation validator (`src/finsight/observability/citation_validator.py`) interactively—switching presets (`100% Grounded`, `Hallucinated ID Injected`, `Uncited Claim`) or editing sample answers to observe live valid vs. unknown `[ID ...]` matches and `citation_coverage` calculation—and inspect how `sanitize_telemetry_attributes` (`src/finsight/observability/redaction.py`) strips passwords, API keys, DSNs, and raw prompts before saving spans.

**Why this priority**: Citation hallucinations and accidental credential/PII logging are silent risks in AI production systems. Interactive testing makes both safeguards intuitive in seconds.

**Independent Test**: Render `ObservabilityPage` offline, switch to `Hallucinated ID Injected`, verify invalid citation detection and `50.0%` coverage calculation; switch to `PII Redaction & Waterfall`, confirm raw sensitive keys (`password`, `api_key`, `prompt`, `dsn`) are scrubbed cleanly while safe fields (`latency_ms`, `mode`) survive.

---

### User Story 2 — Visual Gantt Span Waterfall for Demo & Live Traces (`P2`)
Learners inspecting either offline demo traces (`Healthy Hybrid Chat` vs `Fallback + Invalid Citation`) inside the Observability Lab OR live clicked traces (`Inspect spans`) see a visual timing waterfall showing relative span offsets, durations, span kinds (`retrieval`, `rerank`, `provider`, `tool`, `citation`), statuses, and clickable span attribute inspection.

**Why this priority**: Flat span tables hide critical-path bottlenecks. Visual Gantt bars immediately show whether retrieval (40 ms) or LLM synthesis (220 ms) consumed the request budget.

**Independent Test**: Render `ObservabilityPage` with mocked trace spans, verify Gantt bars render for both demo scenarios and clicked live traces without disturbing `View OTLP JSON` or threshold editing.

---

### User Story 3 — Interactive RBAC 16-Scope Permission Tester (`P1`)
Visitors and admins opening **Workspace admin** (`/admin`)—even when `AUTH_ENABLED=false`—can test all 3 RBAC roles (`viewer`, `analyst`, `admin`) across all 16 permission scopes (`retrieval:read` .. `admin:runs_purge`) defined in `src/finsight/enterprise/security.py`, seeing exact `200 ALLOWED` vs `403 FORBIDDEN` decisions and role counts (`5 / 16`, `10 / 16`, `16 / 16`).

**Why this priority**: Learners running local dev (`AUTH_ENABLED=false`) previously saw only a static notice on `/admin`. Exposing the interactive RBAC matrix and security sandboxes lets every user study enterprise governance immediately.

**Independent Test**: Render `AdminPage` with `authEnabled={false}` or `{true}`, toggle roles `viewer` -> `analyst` -> `admin`, confirm scope counts (`5 / 16` -> `10 / 16` -> `16 / 16`) and `403 FORBIDDEN` enforcement on `admin:keys`.

---

### User Story 4 — Multi-Tenant Isolation Visualizer & API Key Hashing Walkthrough (`P2`)
Learners on `/admin` can toggle caller identity between `Acme Capital (acme)` and `Northstar Research (northstar)` to inspect how `visibility_matches()` / Qdrant `tenant_id` filtering shares public SEC chunks globally while strictly isolating private tenant memos—and step through FinSight's 3-step `fs_live_` SHA-256 hashing & zero-downtime key rotation lifecycle.

**Why this priority**: Demonstrates fail-closed tenant boundaries and one-way secret hashing visually without risk of touching live production tenant data.

**Independent Test**: Toggle caller org from `Acme Capital` to `Northstar Research` in `EnterpriseLabSandbox`, assert Northstar sees public + Northstar private memos while Acme memos move to `Blocked at Index Boundary`, and step through `Key Hashing & Rotation`.

## Requirements *(mandatory)*

- **FR-001**: `observabilitySim.ts` MUST match `citation_validator.py` and `redaction.py` logic accurately.
- **FR-002**: `enterpriseSim.ts` MUST match `ROLE_PERMISSIONS` (`viewer: 5`, `analyst: 10`, `admin: 16`) in `security.py` and `visibility_matches` in `filters.py`.
- **FR-003**: Preserve all existing selectors/roles in `ObservabilityPage.test.tsx` (`getByDisplayValue('5000')`, `role="status"`, `Inspect spans`, `View OTLP JSON`) and `AdminPage.test.tsx` (`getByRole('tab', { name: /api keys/i })`, `getByDisplayValue('500')`, `role="status"`).
- **FR-004**: GPU-only Framer Motion (`opacity`, `y`, `scaleX`), Web Audio feedback, FinSight Obsidian tokens, zero `Module N`/`Phase N`, responsive `<= 960px` and `<= 640px`.
- **FR-005**: Synchronize Handbook Chapter 09, `PROJECT_MAP`, `README.md`, and `docs/LEARNING_NOTEBOOK.md`.
