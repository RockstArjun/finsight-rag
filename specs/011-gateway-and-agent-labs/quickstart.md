# Quickstart Verification: AI Gateway & Agent Runtime Learning Labs

## 1. Automated Verification (Offline)

```bash
cd web
npm run format:check
npm run test:coverage
npm run typecheck
npm run lint
npm run build
```

## 2. Live Browser Smoke Test (`/gateway` & `/agents`)

1. Rebuild frontend cleanly without disturbing `finsight-api` / Floci RDS / Redis:
   ```bash
   docker compose up -d --no-deps --build web
   ```
2. Open `http://localhost:5174/gateway` (after signing in via starter roles from `/handbook`):
   - In **AI Gateway Sandbox**, switch between all 4 policy scenarios (`Happy Grounded Stream`, `Rate Limit -> Safe Fallback`, `Timeout (Double-Billing Guard)`, `Mid-Stream Failure`). Toggle `Fallback provider` OFF/ON and `Max attempts` (`1..3`).
   - Switch to **Token & Cost Estimator** and compare Ollama (`$0`) vs `gpt-6-luna`, `gemini-3.8-flash`, and `claude-sonnet-5`.
   - Click **Load offline demo stream** to inspect the `SSE Frame Timeline`, `[ID ...]` verified citation chips, and highlighted evidence passages even when Ollama is stopped.
3. Open `http://localhost:5174/agents`:
   - In **Agent State Machine Lab**, step forward (`Next step`) through `Research + Math`, `AAPL vs MSFT Comparison`, `Zero-Evidence Abstention`, and `Guardrail & Cooperative Cancel`; click any state pill to view allowed outgoing transitions.
   - Switch to **Calculator & Tool Allowlist**, compute a growth rate and profit margin, and test blocked tools (`run_shell`, `drop_table`) vs approved tools.
   - Click a **Guided Workflow Preset** in Section `01` to prefill and submit a bounded run, observing the live state machine highlight its trace.
