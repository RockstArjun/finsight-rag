# Feature Specification: Multi-Provider AI Gateway

**Feature Branch**: `003-multi-provider-ai-gateway`  
**Created**: 2026-12-13  
**Status**: Implemented  
**Input**: User description: Begin Module 2 after completing Module 1; build a multi-provider AI gateway.

## User Scenarios & Testing

### User Story 1 - Use a selected model through one interface (Priority: P1)

As a developer running FinSight, I can select an AI provider and model in configuration and use a consistent chat interface, while keeping local Ollama as the default.

**Why this priority**: It replaces scattered provider-specific construction with the base capability every later gateway feature needs.

**Independent Test**: With a fake provider and a local Ollama-compatible fake, run a chat request and verify consistent response and usage types without a live model, network, or credentials.

**Acceptance Scenarios**:

1. **Given** Ollama is selected, **When** an existing FinSight generation path requests a model, **Then** it obtains an Ollama-backed implementation through the gateway and preserves current behavior.
2. **Given** an unsupported provider or model, **When** gateway configuration is loaded, **Then** startup reports a clear, actionable configuration error without making a provider call.
3. **Given** a provider response, **When** normalized, **Then** provider/model identity, content, finish reason, and any available token usage are represented consistently.

### User Story 2 - Use opt-in cloud providers (Priority: P2)

As a developer, I can opt into OpenAI, Anthropic, or Gemini using environment-provided credentials, so I can compare supported models without changing FinSight agent logic.

**Why this priority**: Provider choice is the gateway's main extension value, while local-first operation should remain usable without cloud accounts.

**Independent Test**: Contract tests with mocked SDK clients verify message conversion, normalized output, missing-key errors, and provider error translation for each adapter.

**Acceptance Scenarios**:

1. **Given** a supported cloud provider and credential are configured, **When** a chat request is sent, **Then** its adapter returns the shared response shape.
2. **Given** the configured cloud credential is absent, **When** that provider is initialized, **Then** the gateway fails clearly and does not leak the credential or prompt in logs.
3. **Given** provider SDKs are not installed, **When** a different provider is selected, **Then** local Ollama use remains unaffected and selecting the missing adapter explains the optional dependency to install.

### User Story 3 - Stream responses and recover safely (Priority: P3)

As a user, I can receive generated text incrementally and, when configured, fall back to an alternate provider after a retryable failure before any text has been emitted.

**Why this priority**: Streaming and bounded recovery improve responsiveness and resilience, but depend on normalized provider configuration and adapters.

**Independent Test**: Deterministic async fakes simulate delayed chunks, timeouts, transient failures, permanent failures, and failures before or after first output.

**Acceptance Scenarios**:

1. **Given** streaming is requested, **When** the provider emits chunks, **Then** FinSight yields ordered text events and a terminal event containing available normalized usage.
2. **Given** a retryable failure occurs before the first emitted chunk and fallback is configured, **When** the fallback provider succeeds, **Then** the caller receives one coherent stream and fallback metadata records the selected provider.
3. **Given** text has already been emitted, **When** the provider fails, **Then** FinSight reports a stream failure and does not silently restart on another model.
4. **Given** a non-retryable failure or exhausted request deadline, **When** recovery is evaluated, **Then** no unbounded retries or fallback cascade occurs.

### User Story 4 - Inspect bounded usage and cost (Priority: P3)

As a developer, I can inspect normalized token counts and a cost estimate when pricing data is configured, so provider comparisons are transparent.

**Why this priority**: Usage accounting enables cost-aware model choice, but correctness depends on provider-reported usage and maintained rate data.

**Independent Test**: Fixture responses with reported, partial, and absent token usage verify clear provenance and no fabricated costs.

**Acceptance Scenarios**:

1. **Given** a provider reports token usage, **When** the response is normalized, **Then** input/output/total counts are recorded with reported provenance.
2. **Given** usage is missing, **When** a request completes, **Then** unknown values remain unknown unless an explicitly configured estimator supplies an estimate.
3. **Given** no matching price configuration exists, **When** cost is requested, **Then** cost is marked unavailable rather than presented as zero.

### User Story 5 - Use the gateway from the research workbench (Priority: P1)

As a researcher, I can choose a configured provider/model, ask a question over retrieved filing evidence, and watch the answer stream with citations and honest usage/cost metadata.

**Independent Test**: API and React tests use fake retrieval and provider streams to cover success, unavailable providers, cancellation, citations, and unknown usage/cost without live credentials.

**Acceptance Scenarios**:

1. **Given** a configured provider and a query, **When** I start a research chat, **Then** the UI streams the answer and displays the exact retrieved evidence used as context.
2. **Given** a provider emits terminal metadata, **When** the stream completes, **Then** the UI shows provider/model, token-usage provenance, cost provenance, and bounded attempt outcomes.
3. **Given** Ollama or a cloud provider is unavailable, **When** a request fails, **Then** the UI shows a sanitized actionable error and keeps the retrieval workbench usable.

## Edge Cases

- Provider emits an empty stream, malformed usage, or duplicate terminal event.
- Caller cancellation occurs during generation or a retry wait.
- A provider times out after it may have accepted/billed a request; retries must be bounded and outcomes marked uncertain where applicable.
- Cloud credentials are missing, invalid, or accidentally included in exception text.
- Model name is valid for one provider but not another.
- Provider streaming API cannot report final token usage.
- A retryable failure occurs after partial output; never splice a new completion into it.

## Requirements

### Functional Requirements

- **FR-001**: System MUST expose one typed chat generation interface independent of the provider SDK.
- **FR-002**: System MUST keep Ollama as the default provider and preserve local-first operation.
- **FR-003**: System MUST support provider/model selection through validated configuration.
- **FR-004**: System MUST provide adapters for Ollama, OpenAI, Anthropic, and Gemini, with cloud credentials supplied only via environment or a secret provider.
- **FR-005**: System MUST load provider SDK dependencies lazily or as optional extras so unselected providers are not required.
- **FR-006**: System MUST normalize messages, response text, finish reason, model/provider identity, and available usage into shared types.
- **FR-007**: System MUST support synchronous generation and asynchronous streaming with cancellation.
- **FR-008**: System MUST support an explicitly configured fallback chain and bounded retry/timeout policy.
- **FR-009**: System MUST only switch provider before streaming output has been emitted; it MUST fail the stream after partial output.
- **FR-010**: System MUST record provider-reported usage distinctly from estimated usage and MUST NOT invent token usage or costs.
- **FR-011**: System MUST calculate request cost only from an explicitly versioned/configured price table and mark missing prices as unavailable.
- **FR-012**: System MUST provide sanitized typed errors for configuration, authentication, rate-limit, timeout, and provider failures.
- **FR-013**: System MUST NOT log prompts, generated content, credentials, or provider exception text without sanitization.
- **FR-014**: Existing retrieval, embedding, API, and UI behavior MUST remain compatible unless intentionally migrated in this feature.
- **FR-015**: The API MUST expose safe provider/model configuration metadata without returning credential values.
- **FR-016**: The React workbench MUST expose configured provider/model selection and stream a retrieval-grounded answer with its evidence, usage, cost, and attempt metadata.
- **FR-017**: Streamed generation MUST preserve cancellation and fallback rules and MUST NOT log prompts, completions, or secrets.

### Key Entities

- **ProviderConfig**: Provider id, model id, endpoint/options, credential reference, timeout, retry and fallback settings.
- **ChatRequest**: Messages, optional generation settings, correlation id, and streaming preference.
- **ChatResponse**: Content, provider/model identity, finish reason, normalized usage, and attempt metadata.
- **Usage**: Input/output/total token counts and provenance (`reported`, `estimated`, or `unavailable`).
- **Cost**: Optional amount/currency, price-table version, and availability/provenance.
- **StreamEvent**: Ordered text chunks, terminal usage/metadata, or sanitized failure.

## Success Criteria

### Measurable Outcomes

- **SC-001**: All four adapters pass the same offline contract suite without live credentials or network access.
- **SC-002**: Existing default Ollama chat flow uses the gateway with no caller-facing behavior regression.
- **SC-003**: Each failure-injection scenario terminates within the configured deadline and retry limit.
- **SC-004**: Every successful response identifies the provider/model and explicitly represents usage provenance.
- **SC-005**: Credential and prompt canary strings are absent from captured logs and sanitized errors.
- **SC-006**: A reviewer can switch provider/model and run the documented example by changing configuration only.
- **SC-007**: A reviewer can run the evidence-grounded streamed chat from React and inspect citations plus provider, model, usage/cost provenance, and safe errors.

## Assumptions

- Ollama remains the default for privacy, cost, and development simplicity.
- OpenAI, Anthropic, and Gemini SDKs are opt-in dependencies; there is no requirement to configure live cloud keys for development or tests.
- LangChain remains in existing agent code initially, but the gateway owns model creation and normalized boundary behavior; avoid forcing a repository-wide rewrite.
- Provider prices change over time; any cost table is explicit, versioned configuration and missing entries are not guessed.
- Embedding model selection is outside this chat gateway's initial scope; Module 1's embedding wrapper remains separate.
- This module is a portfolio-grade local application capability, not a promise of enterprise secret management or multi-tenant isolation.
