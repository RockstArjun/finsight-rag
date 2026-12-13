# Gateway Contract

## Provider adapter

An adapter supports normalized synchronous completion and asynchronous streaming. It receives a validated `ChatRequest` plus provider config and returns normalized `ChatResponse` / ordered `StreamEvent` values. Adapters raise only typed, sanitized gateway errors across the boundary.

## Gateway behavior

- Select provider/model from validated configuration, with request overrides allowed only for configured providers/models.
- Enforce attempt timeout and total deadline.
- Retry only classified retryable failures, up to the configured bound.
- Invoke at most one explicit fallback target.
- For streaming, fallback only before the first non-empty text event; after that, emit a terminal error and do not restart.
- Preserve reported usage; mark estimated and unavailable values explicitly.
- Expose no provider SDK types to callers.

## Configuration contract

```yaml
ai:
  default_provider: ollama
  providers:
    ollama:
      model: gemma4:12b-mlx
      base_url: http://localhost:11434
      timeout_seconds: 60
    openai:
      model: <configured-model>
      api_key_env: OPENAI_API_KEY
      enabled: false
  policy:
    max_attempts: 2
    fallback: null
```

Cloud key values MUST be resolved from environment/secret storage at runtime and MUST NOT be committed in configuration files.

## Compatibility contract

Existing callers constructing an Ollama-compatible chat model receive the same text content and continue to work during migration. Gateway usage/metadata is available to new callers without changing retrieval or embedding APIs.
