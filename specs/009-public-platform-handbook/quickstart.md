# Quickstart: Spec 009 — Public Platform Handbook & Auto-Seeded Roles

## 1. Open Public Handbook Without Logging In
1. Start the stack (`AUTH_ENABLED=true` in `.env` + `npm run up:build` or native API + Vite).
2. Visit `http://localhost:5174/` directly (default landing page; `/handbook` and `/guide` are aliases), visit `/retrieval` for the Retrieval Lab, or visit `/login` and click **"Platform Handbook (No Login Needed)"**.
3. Verify you can:
   - Read all 10 beginner-friendly chapters (`Start Here` through `Production Infra, Obsidian Theme & Spec Kit Playbook`), with the sticky left Search & Chapter TOC pinned to the top while scrolling.
   - Toggle **Mermaid Diagram Visual / Source** and copy diagram syntax or copyable worked examples.
   - Filter folders inside the **Project Folder Map**.
   - Click **"Use this role -> Sign In"** on `admin@acme.com`, `analyst@acme.com`, `viewer@acme.com`, or `partner@northstar.com` to route to `/login` and prefill `LoginPage` automatically.

## 2. Verify Auto-Seeded Starter Users in PostgreSQL
```bash
curl -s http://127.0.0.1:8001/api/v1/health | python -m json.tool
# Expect: "demo_accounts_seeded": true
```
Test logging in as `admin@acme.com` (`AdminPass123!`) and `partner@northstar.com` (`NorthstarPass123!`) via the UI or `POST /api/v1/auth/login`.

## 3. Run Verification Suites
```bash
PYTHONPATH=src .venv/bin/ruff check src/finsight/api src/finsight/config src/finsight/enterprise src/finsight/evaluation src/finsight/jobs src/finsight/llm src/finsight/migrations src/finsight/observability src/finsight/runtime src/finsight/tools tests/unit tests/security tests/integration/test_enterprise_postgres.py tests/integration/test_migrations_postgres.py tests/integration/test_observability_postgres.py scripts/run_eval.py scripts/bootstrap_enterprise.py scripts/migrate.py scripts/sync_theme.py ops/backup
make test-coverage
cd web && npm run format:check && npm run test:coverage && npm run typecheck && npm run lint && npm run build
```
