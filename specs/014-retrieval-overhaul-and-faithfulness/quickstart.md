# Quickstart & Verification: Spec 014

## 1. Run Offline Evaluation Gate & Unit Suites
```bash
PYTHONPATH=src .venv/bin/python scripts/eval_gate.py
make test-coverage
cd web && npm run test:coverage && npm run typecheck && npm run lint && npm run build
```

## 2. Try Interactive Faithfulness Sandbox in `/evaluation`
1. Open `http://localhost:5174/evaluation` (works offline without Ollama!).
2. Locate **05 · FAITHFULNESS & NUMERIC FACT-CHECK SANDBOX**.
3. Toggle between **Grounded AAPL Summary (`100%`)**, **Silent Numeric Hallucination (`$34.1B` vs `$31,370M`)**, and **Uncited & Fabricated ID**, or edit numbers directly in the response box to watch claim-level attribution and numeric accuracy recompute in real time.

## 3. Verify Cache & Fast Reranker via API
```bash
# Inspect retrieval cache hit/miss counters & backend mode
curl -s http://127.0.0.1:8001/api/v1/retrieval/cache/stats | python3 -m json.tool

# Run a deterministic faithfulness audit over HTTP
curl -s -X POST http://127.0.0.1:8001/api/v1/evaluation/faithfulness \
  -H "Content-Type: application/json" \
  -d '{"answer":"Apple FY2024 R&D was $34.1B [ID c1].","evidence":[{"chunk_id":"c1","text":"(in millions) Research and development: $31,370"}]}' | python3 -m json.tool
```
