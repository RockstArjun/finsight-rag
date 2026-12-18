# Quickstart Verification: Evaluation Learning Lab

## 1. Offline Automated Verification

```bash
# Backend checks & unit tests (no Docker/Ollama required)
.venv/bin/ruff check src/finsight/api src/finsight/evaluation tests/unit/test_evaluation_report.py
PYTHONPATH=src .venv/bin/python scripts/sync_theme.py --check
make test-coverage

# Frontend checks & unit tests
cd web
npm run format:check
npm run test:coverage
npm run typecheck
npm run lint
npm run build
```

## 2. Live Docker Stack Smoke Verification

1. Rebuild API + Web safely without breaking Floci RDS/Redis wiring:
   ```bash
   npm run up:build
   ```
2. Verify compact evaluation report size (`< 30 KB` instead of `~3.7 MB`):
   ```bash
   curl -s http://127.0.0.1:8000/api/v1/health
   curl -s http://127.0.0.1:5174/evaluation -I
   ```
3. Open `http://127.0.0.1:5174/evaluation` (after signing in with a demo role from `/handbook`, e.g. `admin@acme.com` / `AdminPass123!`):
   - Experiment with **Metric Playground** presets (`Buried Answer (#4)`, `Reranker Rescue`, `Perfect Rank #1`), move slots `↑` / `↓`, toggle grades `0..3`, and expand `"Show formula math"`.
   - Grade any candidate in **Human Relevance Labels** (`0..3`) and watch the **Live Score Preview** update immediately before clicking `Save draft` / `Complete review`.
   - Switch between `Recall@5`, `Recall@10`, `MRR`, and `nDCG@10` in the **Benchmark Visualizer**, filter per-query slices (`Reviewed` / `No relevant`), and click `"Inspect & grade ↑"` on `eval_007` or `eval_001` to jump directly to its review panel.
