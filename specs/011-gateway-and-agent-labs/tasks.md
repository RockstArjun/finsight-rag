# Tasks: Spec 011 — AI Gateway & Controlled Agent Runtime Learning Labs

## Setup & Spec Kit
- [x] **T001** Pull clean `main`, remove merged `feat/010-evaluation-learning-lab`, and create branch `feat/011-gateway-and-agent-labs`.
- [x] **T002** Author Spec Kit `011` artifacts (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/learning-simulators.md`, `quickstart.md`, `tasks.md`).

## AI Gateway Learning Lab (`/gateway`)
- [x] **T003** Implement pure offline engine `web/src/features/ai-gateway/gatewaySim.ts` + unit tests `gatewaySim.test.ts`.
- [x] **T004** Build `GatewayLabSandbox.tsx`, `SseStreamTimeline.tsx`, and `GroundedAnswerView.tsx`.
- [x] **T005** Upgrade `web/src/features/ai-gateway/AiGatewayPage.tsx` with `<LearnBanner>`, collapsible sandbox, guided prompts, offline demo stream, SSE frame capture, Web Audio cues, and Framer Motion.
- [x] **T006** Expand `web/src/features/ai-gateway/AiGatewayPage.test.tsx`.

## Controlled Agent Runtime Learning Lab (`/agents`)
- [x] **T007** Implement pure offline engine `web/src/features/agent-runtime/agentSim.ts` + unit tests `agentSim.test.ts`.
- [x] **T008** Build `StateMachineVisualizer.tsx` and `AgentWalkthroughSandbox.tsx`.
- [x] **T009** Upgrade `web/src/features/agent-runtime/AgentRuntimePage.tsx` with `<LearnBanner>`, collapsible walkthrough sandbox, guided presets, live `StateMachineVisualizer`, `Idempotency-Key` chip, Web Audio cues, and Framer Motion.
- [x] **T010** Expand `web/src/features/agent-runtime/AgentRuntimePage.test.tsx`.

## Styling, Docs & Final Verification
- [x] **T011** Add responsive FinSight Obsidian styles for both labs to `web/src/styles.css`.
- [x] **T012** Synchronize Handbook Chapters 07–08, `PROJECT_MAP` (`handbookData.ts`), `README.md`, and `docs/LEARNING_NOTEBOOK.md`.
- [x] **T013** Pass all backend (`ruff`, `sync_theme.py --check`, `bash -n`, `pytest`) and frontend (`npm audit`, Prettier, Vitest coverage, `tsc -b`, `oxlint`, `vite build`) quality gates.
- [x] **T014** Safely rebuild live web container (`docker compose up -d --no-deps --build web`) and smoke test `/api/v1/health`, `/gateway`, `/agents`, and `/handbook`.
