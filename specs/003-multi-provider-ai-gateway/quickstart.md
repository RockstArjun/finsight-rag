# Quickstart: Multi-Provider AI Gateway

## Default local use

1. Start the existing Ollama service and ensure the configured local model is available.
2. Keep `AI_DEFAULT_PROVIDER=ollama` (the default) and configure model/base URL using the existing environment/configuration pattern.
3. Run the existing FinSight generation command; the gateway should select Ollama without cloud credentials.

## Optional cloud use

1. Install only the desired provider extra.
2. Set that provider's API key in the environment or secret manager; do not put its value in YAML or `.env.example`.
3. Explicitly set the default provider/model.
4. Review the provider's data handling before sending filing context to it.

## Offline tests

Run the gateway unit and contract suite with pytest. All default tests use fake adapters and fake SDK clients; no provider credentials, internet, Docker, or Ollama are needed. The optional Ollama smoke test requires Ollama and the selected model and is excluded from the default test suite.

## Safety expectations

- Local Ollama stays the default.
- Fallback is off unless configured.
- Token and cost fields may be unavailable.
- A stream cannot transparently switch models after text has been shown.
