# Implementation Plan: AI Gateway & Controlled Agent Runtime Learning Labs

**Branch**: `feat/011-gateway-and-agent-labs` | **Date**: 2026-12-19 | **Spec**: [spec.md](spec.md)

## Summary

Upgrade `/gateway` (**AI Gateway & Grounded Chat**) and `/agents` (**Controlled Agent Runtime**) cleanly on the frontend without altering backend API contracts—pair deterministic pure TypeScript policy/cost/state-machine simulators with live SSE/trace visualizers, guided prompts/presets, Learn Banners, Framer Motion, and Web Audio sound cues.

## Technical Context

- **Frontend Stack**: React 19, TypeScript, Framer Motion (`MotionConfig reducedMotion="user"`), procedural Web Audio (`useSound()`), FinSight Obsidian tokens (`configs/theme.json` -> `web/src/theme/tokens.css`).
- **Backend Parity Sources**:
  - `src/finsight/llm/gateway.py`, `src/finsight/llm/types.py`, `configs/pricing.yaml`
  - `src/finsight/runtime/engine.py`, `src/finsight/tools/financial_calculator.py`
- **Zero New Dependencies**: Pure TypeScript simulation modules + CSS/Framer Motion bars; `0` npm package additions.

## Constitution Check

- **I. Evidence-Grounded Financial Answers**: Grounded Citation Verification strip checks every `[ID chunk_id]` against retrieved evidence; Zero-Evidence Abstention scenario demonstrates safe abstention.
- **II. Testable Retrieval & Workflow Quality**: Deterministic `gatewaySim.ts` & `agentSim.ts` unit tests validate pricing math, retry/timeout policy rules, financial arithmetic, allowlist rejection, and state transitions offline.
- **III. Secure Document Boundaries**: Provider credentials stay server-side; Tool Allowlist explicitly rejects shell/DB abuse.
- **IV. Provider and Storage Boundaries**: All 4 adapters + local Ollama `$0` fallback + offline demo stream work without requiring cloud keys.
- **V. Observable, Recoverable, Reviewable Workflows**: Exposes real SSE frame sequences, provider attempt outcomes (`ErrorCategory`), `Idempotency-Key` protection, and crash recovery states cleanly.
- **VI. Beginner-Friendly Educational Clarity & Attribution**: Follows `AGENTS.md` strictly with plain-English intuition, zero `Module N`/`Phase N` labels, responsive UI, and synchronized Handbook + `LEARNING_NOTEBOOK.md`.
