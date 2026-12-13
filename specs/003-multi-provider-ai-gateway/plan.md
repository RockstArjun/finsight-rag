# Implementation Plan: Multi-Provider AI Gateway

**Branch**: `003-multi-provider-ai-gateway` | **Date**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/003-multi-provider-ai-gateway/spec.md`

## Summary

Introduce a typed gateway for chat generation, keep Ollama as the default, and add optional OpenAI, Anthropic, and Gemini adapters. Integrate existing generation entry points through a factory while leaving embeddings and retrieval untouched. Normalize output, usage, sanitized errors, sync calls, and async streaming. Restrict retries/fallback to bounded retryable failures before any stream content is emitted. Attribute usage as provider-reported, estimated, or unavailable, and only calculate cost using explicit versioned pricing configuration.

## Technical Context

**Language/Version**: Python 3.11+  
**Primary Dependencies**: Existing LangChain/Ollama stack; optional official provider SDKs behind adapter boundaries; Pydantic for configuration/types if already available  
**Storage**: No new persistent storage; configuration and in-memory per-request metadata  
**Testing**: pytest with adapter contract fakes; optional provider SDK tests isolated from network  
**Target Platform**: Local development and Python API/CLI runtime  
**Project Type**: Single Python package with React frontend already present  
**Performance Goals**: Gateway adds no material overhead beyond normalization (target <10 ms outside SDK call); request duration bounded by configured total deadline  
**Constraints**: Offline tests; no secrets in repo/logs; lazy optional SDK imports; preserve Ollama defaults; no automatic cloud data transfer  
**Scale/Scope**: One configured default provider per process plus per-request model override where explicitly allowed; four chat adapters; no embedding-provider migration

## Constitution Check

- Evidence grounded answers: PASS — gateway does not change retrieval evidence/citation rules.
- Testable behavior: PASS — common offline provider contract and failure-injection tests.
- Secure boundaries: PASS — local default, secret references via environment, sanitized errors/logs.
- Provider boundary: PASS — central purpose of this feature; no business code imports provider SDKs.
- Observable/recoverable workflow: PASS — bounded retries, deadline, attempt identity, explicit post-partial-stream failure.
- Python and existing package layout: PASS — modules under `src/finsight/llm/`.
- Tests independent of Docker/network: PASS — fake adapters/SDK clients; opt-in smoke checks only.

**Post-design check**: PASS. No constitution exceptions requested.

## Project Structure

### Documentation (this feature)

```text
specs/003-multi-provider-ai-gateway/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── gateway.md
└── tasks.md
```

### Source Code

```text
src/finsight/llm/
├── __init__.py
├── config.py          # Provider/model and policy validation
├── types.py           # Shared request, response, usage, stream and error types
├── gateway.py         # Factory, sync/async entry points, bounded fallback
├── pricing.py         # Explicit versioned price lookup and cost calculation
└── providers/
    ├── __init__.py
    ├── base.py         # Adapter protocol
    ├── ollama.py
    ├── openai.py
    ├── anthropic.py
    └── gemini.py

configs/
├── models.yaml         # Default and provider/model settings (no secret values)
└── pricing.yaml        # Optional versioned model prices

tests/
├── contract/test_llm_provider_contract.py
├── unit/test_llm_gateway.py
├── unit/test_llm_streaming.py
├── unit/test_llm_pricing.py
└── integration/test_llm_ollama.py # opt-in; requires running Ollama/model
```

**Structure Decision**: Keep provider abstractions inside the existing `src/finsight` Python package; optional SDKs are loaded only by their adapter. Preserve the current LangChain agent interface with a gateway-backed compatibility layer during migration. Frontend work is not part of this module's gateway backend scope.

## Delivery Slices

1. **Foundation**: shared types, config validation, adapter protocol, offline contract harness.
2. **P1 local gateway**: Ollama adapter and compatibility integration for existing generation call sites.
3. **P2 cloud adapters**: OpenAI, Anthropic, Gemini behind optional extras and mocked contract suites.
4. **P3 resilience and observability**: streaming, cancellation, bounded fallback/retries, sanitized errors, attempt metadata.
5. **P3 usage/cost**: reported/estimated/unavailable usage and explicit versioned price table.
6. **Polish**: documentation, optional live Ollama smoke test, broader regression checks.

## Rollout and Compatibility

- Keep current Ollama model and base URL as defaults, sourced from existing configuration/environment.
- Route model construction through the gateway without changing the agent's `llm` call contract in the first integration slice.
- Do not route embedding calls through this gateway.
- No live provider calls during unit tests or default CI.
- Add any provider SDKs as optional extras; do not make a cloud SDK a base install requirement.
- Keep fallback opt-in. Never switch after emitting stream text.

## Complexity Tracking

No constitution violations. Adapter duplication is limited to provider-specific request/response translation; a shared gateway prevents provider details from spreading into agents.
