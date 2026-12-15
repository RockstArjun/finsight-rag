# Tasks: Multi-Provider AI Gateway

**Input**: Design documents from `/specs/003-multi-provider-ai-gateway/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/gateway.md`

**Tests**: Included because the user previously requested test suites and comprehensive verification for this project.

**Organization**: Work is grouped by user story. Complete in priority order; each adapter is required to satisfy the common offline contract.

## Phase 1: Foundation

- [X] T001 [P] Create shared request, response, usage, cost, stream event and typed error models in `src/finsight/llm/types.py`
- [X] T002 [P] Define provider adapter protocol and safe error mapping in `src/finsight/llm/providers/base.py`
- [X] T003 [P] Add configuration schema and validation for provider/model/policy settings in `src/finsight/llm/config.py`
- [X] T004 Add initial model gateway configuration while preserving current defaults in `configs/models.yaml`
- [X] T005 [P] Add provider config and invalid-config tests in `tests/unit/test_llm_config.py`

## Phase 2: User Story 1 - Use a selected model through one interface (Priority: P1)

**Goal**: Route the current Ollama generation path through the gateway without a behavior break.

**Independent Test**: Fakes verify shared request/response contract; optional local smoke test verifies a real Ollama call.

### Tests

- [X] T006 [P] [US1] Add shared provider contract tests for normalized output, finish reason, identity, nullable usage and errors in `tests/contract/test_llm_provider_contract.py`
- [X] T007 [P] [US1] Add gateway factory and model-selection tests using fake adapters in `tests/unit/test_llm_gateway.py`
- [X] T008 [P] [US1] Add Ollama adapter tests with a fake client in `tests/unit/test_ollama_provider.py`
- [X] T009 [P] [US1] Add opt-in Ollama smoke test guarded by explicit environment flag in `tests/integration/test_llm_ollama.py`

### Implementation

- [X] T010 [US1] Implement Ollama adapter using existing Ollama/LangChain dependency in `src/finsight/llm/providers/ollama.py`
- [X] T011 [US1] Implement gateway construction and sync completion path in `src/finsight/llm/gateway.py`
- [X] T012 [US1] Export stable factory/interface from `src/finsight/llm/__init__.py`
- [X] T013 [US1] Add a gateway-backed LangChain-compatible wrapper and preserve `llm.invoke` usage in `src/finsight/llm/compat.py`
- [X] T014 [US1] Route current generation scripts through gateway construction in `scripts/hybrid_rag.py` and `scripts/naive_rag_baseline.py`
- [X] T015 [US1] Document default provider configuration and common failure messages in `README.md`

## Phase 3: User Story 2 - Use opt-in cloud providers (Priority: P2)

**Goal**: Add OpenAI, Anthropic and Gemini adapters without imposing their SDKs on local Ollama users.

**Independent Test**: Mocked provider client contract tests pass without real credentials or network.

### Tests

- [X] T016 [P] [US2] Test OpenAI translation, usage, missing credentials and sanitized failures in `tests/unit/test_openai_provider.py`
- [X] T017 [P] [US2] Test Anthropic translation, usage, missing credentials and sanitized failures in `tests/unit/test_anthropic_provider.py`
- [X] T018 [P] [US2] Test Gemini translation, usage, missing credentials and sanitized failures in `tests/unit/test_gemini_provider.py`
- [X] T019 [P] [US2] Test lazy optional dependency behavior for every provider in `tests/unit/test_optional_provider_dependencies.py`

### Implementation

- [X] T020 [US2] Implement OpenAI adapter with lazy SDK import and normalized usage in `src/finsight/llm/providers/openai.py`
- [X] T021 [US2] Implement Anthropic adapter with lazy SDK import and normalized usage in `src/finsight/llm/providers/anthropic.py`
- [X] T022 [US2] Implement Gemini adapter with lazy SDK import and normalized usage in `src/finsight/llm/providers/gemini.py`
- [X] T023 [US2] Register provider adapters lazily and return actionable optional-dependency errors in `src/finsight/llm/gateway.py`
- [X] T024 [US2] Declare cloud provider packages in optional dependency extras without adding them to base installs in `pyproject.toml`
- [X] T025 [US2] Document provider choice, environment variable names, optional installs and data egress in `README.md` and `.env.example`

## Phase 4: User Story 3 - Stream responses and recover safely (Priority: P3)

**Goal**: Add async streaming, cancellation, bounded retry and safe explicit fallback.

**Independent Test**: Async fakes inject failure, delay, cancellation and partial output deterministically.

### Tests

- [X] T026 [P] [US3] Test ordered stream events, empty streams, completion and cancellation in `tests/unit/test_llm_streaming.py`
- [X] T027 [P] [US3] Test retryable/permanent error classification, deadlines, concurrency and attempt limits in `tests/unit/test_llm_gateway.py`
- [X] T028 [P] [US3] Test pre-output fallback succeeds once and post-output failure never restarts in `tests/unit/test_llm_gateway.py`
- [X] T029 [P] [US3] Test prompt/secret canaries do not appear in captured logs or errors in `tests/unit/test_llm_redaction.py`

### Implementation

- [X] T030 [US3] Implement async provider streaming for Ollama and shared event normalization in `src/finsight/llm/providers/ollama.py` and `src/finsight/llm/types.py`
- [X] T031 [US3] Implement bounded retry/deadline/fallback policy in `src/finsight/llm/gateway.py`
- [X] T032 [US3] Implement streaming adapters for OpenAI, Anthropic, and Gemini with terminal usage handling in their respective `src/finsight/llm/providers/` modules
- [X] T033 [US3] Add sanitized structured gateway outcome logging without content or secret fields in `src/finsight/llm/gateway.py`

## Phase 5: User Story 4 - Inspect usage and cost (Priority: P3)

**Goal**: Normalize provider usage and calculate cost only where configured prices and usage are known.

**Independent Test**: Fixture usage/pricing cases verify correct arithmetic and explicit unknowns.

### Tests

- [X] T034 [P] [US4] Test reported, estimated, partial and unavailable usage provenance in `tests/unit/test_llm_usage.py` and `tests/contract/test_llm_provider_contract.py`
- [X] T035 [P] [US4] Test versioned pricing, decimal arithmetic, unknown model prices and missing token counts in `tests/unit/test_llm_pricing.py`

### Implementation

- [X] T036 [US4] Implement provider usage normalization helpers in `src/finsight/llm/types.py` and provider adapters
- [X] T037 [US4] Implement versioned pricing configuration and cost calculation in `configs/pricing.yaml` and `src/finsight/llm/pricing.py`
- [X] T038 [US4] Attach usage, cost, attempt, and actual model/provider metadata to completion/stream results in `src/finsight/llm/gateway.py`

## Phase 6: Polish and regression

- [X] T039 [P] Add a gateway configuration example with safe defaults in `configs/models.example.yaml`
- [X] T040 [P] Update architecture and module documentation with provider boundaries and data-flow implications in `docs/ARCHITECTURE.md` and `docs/modules/MODULE_2_MULTI_PROVIDER_GATEWAY.md`
- [X] T041 Verify existing module 1 API/retrieval tests remain unaffected and add any needed compatibility tests in `tests/`
- [X] T042 Run formatting, static checks, and the full offline test suite; record exact results and optional Ollama smoke-test prerequisites in the module documentation

## Phase 7: Research workbench integration

- [x] T043 [US5] Add safe provider/model configuration and retrieval-grounded chat-stream API contracts and endpoints.
- [x] T044 [US5] Keep per-request provider/model overrides isolated from shared gateway adapters and validate configured-provider/credential state.
- [x] T045 [US5] Refactor React into app shell, shared API/types, and retrieval/evaluation/AI-gateway feature modules with consistent accessible components.
- [x] T046 [US5] Build provider/model controls, retrieval options, streamed response rendering, evidence citations, usage/cost provenance, attempt details, cancellation, and error states.
- [x] T047 [US5] Add offline API/stream contract tests and React component tests for gateway loading, success, errors, cancellation, and unsupported provider settings.
- [x] T048 [US5] Add Module 2 coverage to the repeatable coverage gates and document local Ollama and optional cloud-provider setup.

## Dependencies and Execution Order

- Foundation (T001–T005) blocks all stories.
- US1 (T006–T015) is the MVP and validates the abstraction against current Ollama usage.
- US2 (T016–T025) follows once the provider contract is stable.
- US3 (T026–T033) depends on shared types and at least the Ollama adapter; each cloud stream implementation depends on its US2 adapter.
- US4 (T034–T038) depends on normalized response/usage from adapters; pricing can be developed alongside stream work after shared types settle.
- Polish (T039–T042) follows all desired user stories.

## Parallel Opportunities

- T001–T003 and T005 are separate foundational files.
- Cloud provider contract tests and adapters (T016–T018, T020–T022) are independent across provider files once the shared contract is frozen.
- Pricing tests/logic (T034–T037) can proceed separately from provider stream mechanics after `Usage` shape is stable.

## Implementation Strategy

Deliver Ollama gateway integration first and validate that slice. Add cloud providers as optional adapters, then resilience/streaming, then usage-based cost. Do not start the cloud adapters before the shared adapter contract tests pass.
