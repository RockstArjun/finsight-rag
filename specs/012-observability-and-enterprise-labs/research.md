# Research & Design Decisions: Spec 012

## 1. Making Security & Observability Teachable in Local Mode (`AUTH_ENABLED=false`)
- **Decision**: Render `<LearnBanner>` and `<EnterpriseLabSandbox />` cleanly on `/admin` even when `AUTH_ENABLED=false`, positioned directly beneath the `LOCAL WORKSPACE MODE` notice. Similarly, expose `<ObservabilityLabSandbox />` on `/observability` for `analyst` and `admin` (while preserving the strict `access restricted` RBAC view for `viewer`).
- **Rationale**: Beginners cloning locally frequently start without auth enabled or without seeded live traces; interactive sandboxes ensure immediate hands-on learning without degrading production RBAC enforcement.

## 2. Preserving Existing Testing Library Selectors Across Rich Labs
- **Finding in Existing Tests**:
  - `AdminPage.test.tsx` calls `getByRole('tab', { name: /api keys/i })` to click the real `API keys` management tab and `getByDisplayValue('500')` to adjust the daily retrieval quota limit.
  - `ObservabilityPage.test.tsx` calls `getByDisplayValue('5000')` to edit max P95 latency and `findByRole('status')` for threshold/purge confirmation banners.
- **Decision**: Name the Enterprise sandbox key lifecycle tab **`Key Hashing & Rotation`** (does not match `/api keys/i`), avoid numeric defaults `'500'` / `'5000'` in sandbox inputs, and omit `role="status"` / `role="alert"` inside offline sandboxes.
- **Rationale**: Maintains 100% compatibility with existing regression tests cleanly.
