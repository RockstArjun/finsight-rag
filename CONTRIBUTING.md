# Contributing to FinSight

Welcome! FinSight is built as an open-source educational AI engineering workbench under the [FinSight Educational & Non-Commercial Software License](LICENSE) by **[Arjun Chauhan](https://www.linkedin.com/in/rockstarjun/)** ([`@RockstArjun`](https://github.com/RockstArjun)).

Before opening a pull request, please follow the branch, commit, Spec Kit, and quality rules below (also codified for AI coding assistants in [AGENTS.md](AGENTS.md)).

---

## 1. Branch Naming Rules

Always branch from an up-to-date `main`:

```bash
git checkout main
git pull --ff-only origin main
```

Use one of two prefixes:
- **`feat/<spec-or-slug>`** — New features, learning labs, endpoints, or documentation milestones (e.g., `feat/009-public-platform-handbook`, `feat/010-evaluation-learning-lab`).
- **`fix/<slug>`** — Bug fixes, test stabilization, security patches, or UI responsiveness fixes (e.g., `fix/evaluation-ollama-fallback`).

---

## 2. Commit Message Format (Conventional Commits)

Every commit message MUST use:

```text
<type>(<scope>): <imperative summary>
```

- **Types**: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`
- **Scopes**: `handbook`, `retrieval`, `evaluation`, `gateway`, `agents`, `enterprise`, `observability`, `infra`, `theme`, `ui`, `learning`
- **Rules**: lowercase summary after `: `, imperative mood ("add", "fix", "update"), no trailing period, max 72 characters.

Examples:
- `feat(handbook): add unauthenticated platform book and mermaid diagrams`
- `fix(enterprise): auto-seed starter roles idempotently on startup`
- `docs(learning): add beginner engineering notebook and conventions`

---

## 3. Spec-Driven Changes & Educational Clarity

- Use **GitHub Spec Kit** under `specs/00N-<slug>/` for new capabilities.
- Keep user-facing documentation, React screens, and API descriptions written in plain, beginner-friendly English without internal coding-agent labels (`Module 1..6` or `Phase 1..N`).
- When changing routes, roles, folders, or workflows, update:
  1. `web/src/features/handbook/handbookData.ts` (interactive UI handbook)
  2. `docs/LEARNING_NOTEBOOK.md` (written learning notes & lessons)

---

## 4. Verification Checklist

Run these checks locally before pushing:

```bash
# Backend lint, theme sync & branch-aware coverage (>= 75%)
PYTHONPATH=src .venv/bin/ruff check src/finsight/api src/finsight/config src/finsight/enterprise src/finsight/evaluation src/finsight/jobs src/finsight/llm src/finsight/migrations src/finsight/observability src/finsight/runtime src/finsight/tools tests/unit tests/security tests/integration/test_enterprise_postgres.py tests/integration/test_migrations_postgres.py tests/integration/test_observability_postgres.py scripts/run_eval.py scripts/bootstrap_enterprise.py scripts/migrate.py scripts/sync_theme.py ops/backup
PYTHONPATH=src .venv/bin/python scripts/sync_theme.py --check
make test-coverage

# Frontend formatting, coverage, typecheck, lint, build & security audit
cd web
npm audit --audit-level=high
npm run format:check
npm run test:coverage
npm run typecheck
npm run lint
npm run build
```
