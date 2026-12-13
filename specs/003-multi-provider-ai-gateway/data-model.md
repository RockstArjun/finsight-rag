# Data Model: Multi-Provider AI Gateway

## ProviderConfig

- `provider_id`: enum/string (`ollama`, `openai`, `anthropic`, `gemini`)
- `model_id`: provider-scoped model name
- `base_url`: optional endpoint, primarily for local/self-hosted providers
- `credential_env`: optional environment variable name, never the secret value
- `timeout_seconds`: positive per-attempt timeout
- `max_attempts`: bounded positive integer
- `fallback_provider` / `fallback_model`: optional explicit single fallback target
- `options`: validated provider-neutral generation options plus a namespaced adapter extension map

## ChatRequest

- `messages`: ordered role/content messages
- `temperature`, `max_output_tokens`, `stop`: optional generation settings
- `correlation_id`: optional trace id
- `stream`: sync or async streaming selection
- `deadline_seconds`: total request budget

## ChatResponse

- `content`: generated text
- `provider_id`, `model_id`: actual selected provider and model
- `finish_reason`: nullable normalized string
- `usage`: `Usage`
- `attempts`: ordered metadata records without content or secret values

## Usage and Cost

- `Usage.input_tokens`, `output_tokens`, `total_tokens`: nullable nonnegative integers
- `Usage.provenance`: `reported`, `estimated`, or `unavailable`
- `Cost.amount`, `currency`: nullable decimal and currency
- `Cost.price_table_version`: nullable configured version
- Unknown price or missing usage stays null and is never coerced to zero.

## StreamEvent

- `event_type`: `text`, `complete`, or `error`
- `sequence`: monotonic event index
- `text`: populated only for `text`
- `usage` and response metadata: populated on `complete` where available
- `error`: sanitized stable category/message on `error`

## ProviderError

- `category`: `configuration`, `authentication`, `rate_limit`, `timeout`, `unavailable`, `invalid_request`, or `internal`
- `retryable`: classification used by bounded policy
- `provider_id`, `model_id`, `correlation_id`: nullable safe identifiers
- `message`: sanitized user-safe summary; raw exception is not exposed

## Relationships and Invariants

- A request selects one `ProviderConfig`; attempts may include that provider and at most the configured fallback target.
- Every response and stream completion identifies the actual provider/model used.
- Only retryable errors can consume another attempt, and all attempts share a total deadline.
- Fallback after non-empty stream output is forbidden.
- `total_tokens` may be derived only when both input and output token counts are known; derivation retains the original reported/estimated provenance.
