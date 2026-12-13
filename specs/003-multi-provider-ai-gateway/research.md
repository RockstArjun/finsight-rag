# Research: Multi-Provider AI Gateway

## Current State

- Ollama chat models are constructed directly in `scripts/hybrid_rag.py` and `scripts/naive_rag_baseline.py` using `ChatOllama`.
- `src/finsight/agents/base.py` accepts an untyped `llm`, leaving construction outside the agent boundary.
- `src/finsight/indexing/embeddings.py` already wraps `OllamaEmbeddings`; embeddings are a separate concern and stay unchanged.
- `configs/models.yaml` currently defines only Ollama generation/embedding models and a reranker.
- Project dependencies are not declared in `pyproject.toml`; existing environment/requirements files need preservation and careful dependency review during implementation.

## Decisions

### Gateway abstraction

Use a small provider protocol and normalized request/response/usage types. Keep provider SDK objects private to adapters. Avoid making an internal universal conversation framework: preserve current LangChain-compatible invocation via a gateway-owned model wrapper while exposing gateway APIs for new async and usage-aware callers.

**Rationale**: the current agent boundary already accepts a chat model object; a wrapper enables a gradual migration without rewriting the graph or prompts.

### Optional dependencies

Keep Ollama in the baseline environment. Declare cloud SDKs in named optional dependency extras and import them only when their provider is selected.

**Rationale**: local development remains offline-capable and selecting one provider does not install or import the others.

### Fallback/retry semantics

Retry only classified transient failures, within a total deadline and maximum attempt count. Fallback is explicitly configured. For streaming, fallback is allowed only before the first content chunk; after partial output, terminate with a typed error.

**Rationale**: switching models mid-answer can silently duplicate or alter user-visible text; retries after ambiguous acceptance can create duplicate cost.

### Usage and pricing

Normalize provider usage but preserve provenance. Treat token fields as optional. Estimate only when an explicit tokenizer/estimation strategy is selected. Compute cost from a versioned price table and return unavailable when model/price is unknown.

**Rationale**: providers expose different usage fields, and model pricing is time-sensitive; fabricated certainty is not acceptable.

### Secret and log handling

Configuration refers to environment variable names, never literal credentials. Errors are mapped to stable categories and sanitized; logs capture provider/model, attempt, duration, outcome, and correlation id but no prompt, output, or raw provider exception.

**Rationale**: cloud prompts contain private research context and SDK exceptions may contain sensitive request material.

## Risks and Mitigations

- SDK streaming APIs differ: adapter contract tests use fake clients and each provider has a small focused translation layer.
- Provider usage can be absent or delayed until stream termination: usage fields remain nullable and stream terminal metadata carries usage when available.
- Pricing configuration becomes stale: include a pricing version/effective date; costs remain unavailable for unlisted models.
- New gateway could change default generation behavior: preserve existing Ollama defaults and add a compatibility test at the existing call boundary.
- Cloud providers transmit prompt/context externally: provider choice remains explicit and local-first; document this in configuration and quickstart.

## Alternatives Considered

- **Keep direct SDK usage in every agent**: rejected because configuration, retry rules, usage, and error handling would diverge.
- **Migrate the whole app to a new orchestration framework**: rejected because it expands scope and couples provider support to agent rewrites.
- **Automatically estimate every token count and cost**: rejected because tokenizers and prices vary; report unknown when information is not available.
- **Allow fallback after streaming starts**: rejected because the user could receive duplicated or inconsistent text.
