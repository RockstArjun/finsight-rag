# Pull Requests, CI, and Branch Protection

This guide records the repository's contribution workflow and explains the settings in `.github/workflows/ci.yml` in beginner-friendly terms. It is the source of truth for how changes reach `main`.

## Current setup

- The repository ruleset **Protect main with CI** is active and targets `main`.
- Changes to `main` must go through a pull request. Force pushes are blocked.
- The CI workflow runs on pull requests targeting `main` and on pushes to `main`.
- The workflow defines two independent required checks: **CI / Backend tests and coverage** and **CI / Frontend tests and coverage**.
- After this workflow first runs, both exact check names must be selected in the ruleset under **Require status checks to pass**. A workflow running successfully does not make it required automatically.
- On the first workflow PR, frontend passed and backend was still running. Wait for both to finish before merging. After the PR is merged, select the two checks in the ruleset if not already selected.

## The normal change flow

1. Start from the latest `main` and create a properly prefixed topic branch following [`CONTRIBUTING.md`](../CONTRIBUTING.md):
   - `feat/<spec-or-slug>` for new capabilities (for example, `feat/009-public-platform-handbook`)
   - `fix/<slug>` for bug fixes (for example, `fix/evaluation-ollama-fallback`)
2. Make a focused change, add/update tests and documentation (including the Platform Handbook and `docs/LEARNING_NOTEBOOK.md` when behavior changes), then run the relevant checks locally.
3. Commit using Conventional Commits (`<type>(<scope>): <imperative summary>`) and push the branch.
4. Open a pull request with a title, summary, test results, and known limitations.
5. GitHub Actions runs the backend and frontend jobs. Fix failures, push another commit, and wait for the updated checks.
6. Merge only after required checks are green and the pull request's review requirements are met.
7. Update local `main` with `git switch main && git pull --ff-only origin main` before beginning the next change.

Do not bypass a failing check just to merge. Read the failed job log, reproduce the failing command locally, fix the underlying issue, then push a correction.

## What the workflow configuration means

| Setting | Meaning |
|---|---|
| `name: CI` | Workflow's display name in the Actions tab. Job check names appear as `CI / <job name>`. |
| `on.pull_request.branches: [main]` | Run CI for pull requests whose target branch is `main`. This does not mean the PR's source branch must be named `main`. |
| `on.push.branches: [main]` | Also run CI after changes land on `main`, giving a post-merge record. |
| `permissions: contents: read` | Give the workflow token read-only repository-content access. Tests do not need permission to write issues, releases, or packages. |
| `concurrency.group` | Give runs for the same PR/ref a shared group name so GitHub can identify redundant runs. |
| `cancel-in-progress: true` | Cancel an older run when a new commit arrives for that same PR/ref, saving runner time. |
| `runs-on: ubuntu-latest` | Use a GitHub-hosted Ubuntu machine for the job. Backend and frontend run in separate clean machines. |
| `actions/checkout@v7` | Download this commit's repository files onto the runner. |
| `actions/setup-python@v7` | Install Python 3.11 and cache pip packages using `requirements.txt` as the cache key input. |
| `actions/setup-node@v5` | Install Node.js 22 and cache npm packages using `web/package-lock.json`. |
| `pip install -r requirements.txt` | Install the Python dependencies needed by the tests. |
| `npm ci` | Install exactly the locked JavaScript dependency versions. This is reproducible for CI and fails if package metadata and lockfile disagree. |
| Named jobs | Each job becomes a check. With both checks required, one green check cannot hide a failure in the other job. |

The actions are referenced by major version tags for maintainability. For repositories that require immutable action references, pin each action to a reviewed full commit SHA and update those pins deliberately.

## Checks that run

### Backend

1. Ruff checks the maintained API, evaluation, LLM, unit-test, and evaluation-runner paths. There are older lint findings outside those maintained paths; this workflow does not silently make unrelated legacy code a blocker.
2. `make test-coverage` runs `pytest` with branch measurement and creates terminal/XML coverage reports.
3. `pyproject.toml` sets the backend coverage floor to **75%**. Falling below it makes the command fail, which makes the GitHub check red.
4. Some integration tests skip unless their external services or explicit opt-in settings are present. CI tests use fakes and does not require Ollama, Qdrant, or cloud credentials.

### Frontend

1. `npm ci` installs the exact dependency lockfile.
2. `npm run format:check` checks formatting without rewriting files.
3. `npm run test:coverage` runs Vitest/React Testing Library tests and enforces the configured floors: **75% lines, 75% statements, 65% branches, 60% functions**.
4. `npm run typecheck` runs TypeScript's compiler checks.
5. `npm run lint` runs Oxlint.
6. `npm run build` compiles TypeScript and creates the production frontend bundle.

The coverage percentage is a quality signal, not proof that every behavior is correct. Tests still need to assert meaningful behavior, and retrieval quality still requires human evidence judgments.

## How to set the required checks in the ruleset

In this repository, open **Settings → Rules → Rulesets → Protect main with CI**:

1. Confirm enforcement is **Active** and the target branch includes `main`.
2. Enable **Require a pull request before merging** and **Block force pushes**.
3. Enable **Require status checks to pass**.
4. Select **CI / Backend tests and coverage** and **CI / Frontend tests and coverage** from the checks list. GitHub only offers checks it has observed, so wait for the workflow to run at least once if they are not listed yet.
5. If offered, require the branch to be up to date before merging. This causes CI to validate the PR against the latest base branch.
6. Save the ruleset, then verify a pull request shows both checks as required.

Leave the bypass list empty unless there is a deliberate, documented emergency-maintainer policy. Avoid enabling unrelated settings such as signed commits, deployments, or code scanning until those capabilities are actually configured.

## Terms in plain language

- **Workflow:** the YAML recipe GitHub Actions follows.
- **Runner:** a temporary machine that executes the recipe.
- **Job:** a group of steps run on one runner; here backend and frontend are separate jobs.
- **Step:** one command or action in a job.
- **Check/status check:** the success/failure result shown on a PR.
- **Required check:** a status GitHub must see as successful before the ruleset allows merging.
- **Branch rule/ruleset:** repository policy for matching branches, such as `main`.
- **Coverage:** the share of measured code lines/branches/functions exercised by tests; it does not measure test quality by itself.
- **Cache:** saved dependency downloads that make later runs faster; cache contents do not replace lockfiles or tests.
- **Topic branch:** a short-lived branch used to develop one change before merging it through a PR.

## Troubleshooting

- **Check is absent from ruleset selection:** make sure the workflow has run on a PR, then refresh the ruleset page. Select the exact job check name, not just the workflow title.
- **Coverage fails:** inspect the report and add tests for meaningful missing behavior or fix a regression. Do not lower the threshold only to make the run green.
- **Lint fails on untouched legacy code:** confirm the workflow's targeted paths. Expand scope when the affected legacy area is cleaned up, keeping that work reviewable.
- **PR is behind `main`:** update the topic branch from the current main and let CI re-run against the updated commits.
- **CI succeeds but merge remains blocked:** inspect the ruleset target, required-check selection, approval requirements, and whether GitHub asks the branch to be current.
