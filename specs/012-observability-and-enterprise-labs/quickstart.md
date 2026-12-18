# Quickstart Verification: Observability & Enterprise Security Labs

## 1. Automated Verification (Offline)

```bash
cd web
npm run format:check
npm run test:coverage
npm run typecheck
npm run lint
npm run build
```

## 2. Live Browser Smoke Test (`/observability` & `/admin`)

1. Rebuild frontend cleanly without disturbing `finsight-api`:
   ```bash
   docker compose up -d --no-deps --build web
   ```
2. Open `http://localhost:5174/observability` (as `analyst@acme.com` or `admin@acme.com`):
   - In **Citation Validator**, test `100% Grounded`, `Hallucinated ID Injected` (`50.0%`), and `Uncited Claim` (`0.0%`), or type custom `[ID ...]` markers.
   - Switch to **PII Redaction & Waterfall**, inspect stripped keys vs retained fields, and toggle demo Gantt waterfall traces (click any bar to inspect span attributes).
3. Open `http://localhost:5174/admin` (works both in local mode and when signed in as `admin@acme.com`):
   - Toggle `viewer`, `analyst`, and `admin` in **RBAC Permission Tester** (`5 / 16` -> `10 / 16` -> `16 / 16`).
   - Switch orgs in **Tenant Isolation Demo** (`Acme Capital` vs `Northstar Research`) to verify cross-tenant blocking.
   - Step through **Key Hashing & Rotation** (`Issue` -> `SHA-256 Only` -> `Atomic Rotation`).
