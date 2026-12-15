# Module 2 — Multi-Provider AI Gateway

**Status:** Implemented; optional live-provider checks remain opt-in.  
**Spec Kit:** [spec](../../specs/003-multi-provider-ai-gateway/spec.md) · [plan](../../specs/003-multi-provider-ai-gateway/plan.md) · [tasks](../../specs/003-multi-provider-ai-gateway/tasks.md)

## What changed

FinSight has one chat gateway in `src/finsight/llm/`. It normalizes messages, completions, usage, errors, streaming events, attempts, and configured cost across four provider adapters:

- **Ollama** is the default and continues to use the repository's existing LangChain/Ollama integration.
- **OpenAI**, **Anthropic**, and **Gemini** are optional adapters. Their SDKs are imported only when selected, and API keys are referenced by environment-variable name.
- `scripts/hybrid_rag.py` and `scripts/naive_rag_baseline.py` now obtain their chat model through `create_chat_model()`.
- The Module 1 embeddings wrapper, retrieval API, data format, and frontend are not routed through this chat gateway.

## How to run locally

Keep `AI_DEFAULT_PROVIDER=ollama` (the default), make sure Ollama is running, and use the model in `configs/models.yaml` or `GENERATION_MODEL`. For an optional live smoke check:

```bash
FINSIGHT_OLLAMA_SMOKE=1 PYTHONPATH=src pytest -q tests/integration/test_llm_ollama.py
```

Cloud adapters require installing one provider extra and setting the model and key in environment variables. For example:

```bash
pip install -r requirements.txt
pip install -e '.[openai]'
```

Then add `AI_DEFAULT_PROVIDER=openai`, `OPENAI_MODEL`, and `OPENAI_API_KEY` to your ignored `.env` file (or export those environment variables) and run:

```bash
python scripts/hybrid_rag.py "What did the filing report?"
```

Equivalent extras and variables are `.[anthropic]` with `ANTHROPIC_MODEL`/`ANTHROPIC_API_KEY`, and `.[gemini]` with `GEMINI_MODEL`/`GOOGLE_API_KEY`. Review each provider's data handling before sending filing context to it. Do not add key values to YAML or commit them.

## Reliability behavior

- The default attempt limit is one per provider. Retry is bounded by `AI_MAX_ATTEMPTS` (maximum five per provider) and only applies to classified retryable errors with a known safe retry outcome. A configured fallback can have its own bounded attempts. A timeout is marked as an uncertain outcome and is not retried automatically because the provider may already have accepted or billed the request.
- Fallback is off unless `AI_FALLBACK_PROVIDER` names a configured provider. Streaming may switch providers only before any output text has been emitted. A failure after partial output ends that stream with an error event.
- Async streaming observes the request deadline or provider timeout and supports caller cancellation.
- Provider usage fields remain unknown when not reported. Cost is available only when matching model usage and explicit rates exist in `configs/pricing.yaml`.
- `configs/pricing.yaml` includes dated standard text-token reference rates for specific model IDs. Calculated amounts are estimates; cached-token discounts, tier/region differences, tool charges, and provider billing adjustments are not included. Verify the linked official price source and update the table version before using estimates for budgeting. Unlisted models still report cost as unavailable.

## Tests

The offline unit and contract suite uses fake clients and does not need Ollama, API keys, or network access:

```bash
PYTHONPATH=src pytest -q tests/unit/test_llm_config.py tests/unit/test_llm_compat.py tests/unit/test_llm_gateway.py tests/unit/test_ollama_provider.py tests/unit/test_openai_provider.py tests/unit/test_anthropic_provider.py tests/unit/test_gemini_provider.py tests/unit/test_llm_streaming.py tests/unit/test_llm_usage.py tests/unit/test_llm_pricing.py tests/unit/test_llm_redaction.py tests/unit/test_optional_provider_dependencies.py tests/contract/test_llm_provider_contract.py
```

The live Ollama test is skipped unless `FINSIGHT_OLLAMA_SMOKE=1`. Cloud live tests are deliberately absent from default CI.

## Limitations and next learning steps

- Current script callers use the synchronous LangChain-compatible `invoke` bridge; the normalized async gateway is available directly for future API streaming work.
- The FastAPI gateway routes and React AI Gateway tab expose configured provider/model selection, retrieval-grounded streaming, provider fallback metadata, usage/cost fields, and safe errors. Tenant-aware provider secrets and user-level policy controls belong to later modules.
- No cloud SDK calls have been made as part of local tests, and no live cloud credentials are required.
- Pricing is configuration only and needs a maintainer to verify rates; there is no automatic pricing feed or estimated-token tokenizer.
- Adapter contract tests exercise mocked SDK surfaces; run provider-specific, explicitly opted-in smoke checks before depending on a specific cloud account/model.

## What to learn from this module

1. **Adapter pattern**: each provider translates into a stable internal request/response type.
2. **Dependency injection**: tests pass fake clients; application code does not construct vendor SDKs in agents.
3. **Configuration and secrets**: model choice is configuration, while secret values remain outside source control.
4. **Failure policy**: retries, timeouts, and fallback have explicit limits and account for uncertain billing outcomes.
5. **Async streams**: chunks are ordered events; once emitted, they cannot be replaced safely by a second provider's answer.
6. **Usage provenance**: reported counts, estimates, and unavailable data are represented distinctly rather than guessed.

## UI and API integration

The **AI Gateway** tab calls `GET /api/v1/gateway/providers` for safe provider readiness/model metadata and `POST /api/v1/gateway/chat/stream` for server-sent events. The browser submits the prompt, retrieval mode, selected provider/model, and optional ticker. The API retrieves evidence before generation and includes source records with the stream. Credentials stay in API environment configuration. The Ollama provider forwards generation options during streaming.

The frontend is organized by feature under `web/src/features/`, with app wiring, shared API types/client, and shared components in separate folders. Unit tests run with Vitest and React Testing Library; `npm run test:coverage` enforces configured global thresholds.
