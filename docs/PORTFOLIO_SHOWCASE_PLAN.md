# FinSight Portfolio and Public Showcase Plan

## Purpose

FinSight is primarily a skills showcase. The public story should demonstrate product judgment, engineering depth, learning, and evidence of working behavior—not just list technologies. GitHub is the source of truth; Notion organizes the work; Canva helps present selected results; LinkedIn, Instagram, and YouTube Shorts distribute the story.

## Audience and positioning

**Primary audience:** hiring managers, senior engineers, AI platform/retrieval teams, and financial software builders.
**Positioning:** “I’m building and measuring an evidence-backed financial research system, one engineering milestone at a time.”

Show what was built, what was measured, what failed, and what changed. Do not imply production readiness, guaranteed accuracy, customer use, or business outcomes that have not been demonstrated. Clearly label synthetic/demo data and keep credentials, private data, and personal information out of public media.

## Where each artifact lives

| Surface | Role | What belongs there |
|---|---|---|
| GitHub repository | Canonical technical record | Code, specs, ADRs, benchmark methodology/results, setup, architecture, limitations, demo links |
| GitHub Pages or project site (later) | Public front door | Short product overview, architecture image, live/demo video, benchmark highlights, links to repo and posts |
| Notion | Private project cockpit and learning journal | Roadmap, weekly goals, task tracking, decision log, experiment notes, content pipeline, reflection/questions |
| Canva | Reusable visual production | FinSight visual identity, architecture diagram, carousel layouts, short-video covers/end cards, benchmark graphics |
| LinkedIn | Engineering narrative | Problem, design choice, measurable result, lesson, repo/demo link; periodic longer milestone posts |
| Instagram | Visual learning story | Short carousels and reels with one idea per asset, captions and a clear link/CTA |
| YouTube Shorts | Demonstration and discovery | 30–60 second screen-led demos or visual explainers; link to full demo and repository |

Do not duplicate the entire technical record in Notion. Link to canonical GitHub specs and reports; use Notion to manage the work and capture learning.

## Showcase assets to build over time

### Foundation

- A concise GitHub README with accurate status, local setup, architecture, supported workflows, limitations, and measured results.
- One architecture overview diagram and one retrieval-flow diagram, versioned in `docs/`.
- A short product demo using public filing data, with source citations visible on screen.
- A project landing page or GitHub Pages site once there is a stable, safe demo to show.
- A Canva mini brand system: consistent name, palette, typography, logo/wordmark treatment, chart style, and reusable covers. Keep it professional and readable; avoid implying institutional affiliation.

### Per-module evidence

| Module | GitHub artifact | Visual/demo story |
|---|---|---|
| 1. Retrieval | Golden dataset, benchmark command, per-query output, report, failure analysis | “Vector vs BM25 vs hybrid vs reranker” carousel; short clip showing a source-backed answer and benchmark chart |
| 2. Gateway | Provider interface, failure tests, usage schema, traces | “What happens when the primary model times out?” short walkthrough |
| 3. Agent runtime | Workflow spec, trace examples, permission/limit tests | Filing comparison workflow with each step and calculation visible |
| 4. Backend | RBAC model, tenant isolation/security tests, audit examples | Diagram or test walkthrough showing denied cross-tenant access |
| 5. Observability | Trace sample, dashboard, metric definitions | Trace from question to retrieval, model attempt, citation check, and cost/latency |
| 6. Infrastructure | CI, deployment guide, load report, recovery notes | Short deployment demo and a transparent “what I measured” recap |

## Content format and editorial rules

Use one repeatable narrative:

1. **Problem:** what analyst or engineering problem is being addressed?
2. **Decision:** what options were considered and why was one selected?
3. **Evidence:** what code, test, trace, benchmark, or demo supports the claim?
4. **Lesson:** what failed, surprised you, or changed your view?
5. **Next step:** what is the next engineering question?

Recommended repurposing for each meaningful milestone:

- One LinkedIn post with the full engineering context and links to the exact repo artifact.
- One Canva carousel (typically 5–7 concise panels) for an architecture, experiment, or lesson.
- One 30–60 second vertical video for the concrete demo or a single concept; use the same master footage for Instagram Reels and YouTube Shorts, with platform-specific title/caption.
- Optional longer YouTube walkthrough when a complete module produces a worthwhile end-to-end demo.

Do not force a post for every commit. Publish when there is a result, a meaningful design decision, or a useful failure analysis. Never fabricate benchmark scores, user outcomes, or “production-ready” claims. Include limitations and link to the reproducible evidence.

## Canva workflow

1. Create a FinSight project folder and a small reusable visual system.
2. Make master templates for: square/portrait carousel, vertical short cover, architecture diagram, benchmark chart, and end card.
3. For each post, draft factual copy from the corresponding spec, report, or demo transcript.
4. Build the visual once, then adapt/crop for placements while preserving readable text and source labels.
5. Review every slide/frame at mobile size; check numbers against the actual report and citations against the source.
6. Export and archive final assets plus their source design link in Notion. Do not publish automatically; the owner reviews and posts.

Canva Pro can be used for a consistent Brand Kit and reusable designs where those features are available in the connected account. The core workflow does not depend on a particular subscription feature.

## Notion workspace shape

Create or adapt a FinSight project home with:

- **Modules / milestones:** module, status, goal, acceptance evidence, current risk, GitHub spec/report links.
- **Tasks:** task, module, status, owner, dependencies, branch/PR link, learning objective, evidence of completion.
- **Experiments:** question, hypothesis, dataset/corpus/model versions, configuration, metric results, errors, decision.
- **Architecture decisions:** context, options, decision, consequences, revisit trigger, ADR link.
- **Content pipeline:** idea, module, evidence source, channel(s), draft, Canva design, review status, published URL, date, takeaway.
- **Learning log:** concept, what you thought before, what the experiment showed, what you can explain yourself now, next question.

The Notion project home should link to GitHub instead of becoming a second copy of implementation documents.

## GitHub Spec Kit workflow

Use Spec Kit to make feature work reviewable and teachable. Spec Kit provides a project constitution and a feature flow from specification through plan, tasks, implementation, and convergence. For a production-oriented feature, add clarification, checklist, and consistency analysis before implementation.

### Adoption sequence for this existing repository

1. Finish/review and commit the current work so generated scaffolding is easy to inspect and revert.
2. Install the Specify CLI (`uv tool install specify-cli`) and initialize the repository in place for Codex (`specify init --here --force --integration codex`). The `--force` flag permits merging into a non-empty repo and can replace colliding managed files; review the exact diff before proceeding.
3. Create a FinSight constitution: evidence-first answers, explicit uncertainty, deterministic financial arithmetic, least privilege, reproducible evaluation, modular monolith, and human ownership of design/review.
4. Start with one bounded retrieval feature, such as stabilizing source metadata and repeatable chunk identity. Do not attempt to spec the entire platform as one giant feature.
5. Run the Spec Kit steps one at a time and review/edit each artifact before moving forward.

### Per-feature flow

1. `$speckit-specify` — problem, user stories, observable behavior, scope, and out-of-scope items; avoid prescribing implementation here.
2. `$speckit-clarify` — resolve meaningful ambiguities.
3. `$speckit-plan` — architecture, data contracts, interfaces, migration/rollout, and selected stack choices.
4. `$speckit-checklist` — review requirement completeness and quality.
5. `$speckit-tasks` — small, dependency-ordered tasks mapped to stories and evidence.
6. `$speckit-analyze` — identify drift or gaps between spec, plan, and tasks; resolve before coding.
7. Implement one task or small coherent group; inspect the code and run checks you decide are needed.
8. `$speckit-converge` — check implementation against the spec and record unresolved items.
9. Update the spec/plan when reality changes; do not leave artifacts claiming behavior that shipped code does not have.

Command spellings vary by integration. For Spec Kit’s Codex integration, use the installed `$speckit-*` skills in Codex; use terminal commands only for CLI setup. Spec Kit tracks an active feature directory, so check `.specify/feature.json` when switching among feature specs.

## Learning-focused Codex agent practice

The goal is to use agents as focused collaborators while you remain the engineer of record.

### Roles

- **You:** understand the requirement, review architecture and diffs, decide tradeoffs, run/inspect evidence, and explain the result.
- **Lead Codex task:** maintains the spec/task boundary, coordinates work, integrates changes, and explains concepts.
- **Research agent:** read-only comparison of options or documentation with source links.
- **Implementation agent:** one bounded task with named files/interfaces and acceptance criteria.
- **Reviewer agent:** read-only challenge of the final diff, failure cases, security, and mismatch against the spec.

### Delegation rules

- Delegate only independent, bounded tasks with an expected output. Good examples: separate reviewers inspect different modules, or one agent researches an option while the main task writes a spec.
- Keep dependent sequences, decisions, and final integration with the lead.
- Give each write-capable agent exclusive file ownership; do not let agents edit the same files concurrently.
- Prefer a read-only reviewer. Use a separate worktree when parallel implementation is genuinely independent; this repo's current edits should be reviewed before any worktree/branching policy is introduced.
- Require agents to report files changed, evidence gathered, assumptions, and unresolved questions. The lead inspects all changes and owns the final answer.
- Avoid delegation for tiny work or as a token-saving shortcut. Parallel work adds coordination and review effort.

### Learning loop for every task

Before implementation, write your own short explanation of the problem and proposed approach. Ask Codex to challenge it, not replace it. After implementation, walk through the diff and answer: what changed, what invariant does it preserve, how could it fail, and what evidence shows it works? If you cannot explain a component, ask for a smaller walkthrough before moving on.

## Initial publishing cadence

Treat this as a flexible learning cadence, not a deadline:

- **Before building:** publish project intent, scope, architecture, and honest current-state limitations.
- **During Retrieval work:** share one retrieval experiment and one failure/lesson after there is reproducible evidence.
- **After Retrieval benchmarks:** publish benchmark report, a short source-grounded demo, and a technical retrospective.
- **For later pillars:** repeat the evidence → demo → retrospective pattern, maintaining one public project page with links to canonical artifacts.

The first public showcase should make it easy to answer: What problem? What works today? What is being measured? What is not built yet? Where can I inspect the evidence?
