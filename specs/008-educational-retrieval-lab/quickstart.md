# Quickstart Validation: Educational Retrieval Lab (`008`)

1. Verify root licensing & learning docs exist:
   - `LICENSE`, `NOTICE`, `docs/LEARNING_PATH.md`, `README.md` (with GitHub `RockstArjun` & LinkedIn `rockstarjun` attribution).
2. Run backend checks:
   ```bash
   .venv/bin/ruff check src/finsight/api tests/unit/test_corpus_explorer.py tests/unit/test_openapi_docs.py
   PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/unit/test_corpus_explorer.py tests/unit/test_openapi_docs.py
   ```
3. Run frontend checks:
   ```bash
   cd web && npm run format:check && npm run test:coverage && npm run typecheck && npm run lint && npm run build
   ```
4. Start live stack (`npm run up:build`) and verify in browser (`http://localhost:5174`):
   - Confirm `Learn Mode` toggle is active in topbar and `Arjun Chauhan` attribution links appear in sidebar footer.
   - Expand **Explore Indexed Documents & Chunks** to browse tickers, forms, and `prose` vs `table` chunks.
   - Switch to **Compare A vs B** (Hybrid vs Reranked), click a Guided Lesson preset, and inspect side-by-side latency delta, chunk overlap, and rank-shift badges (`↑ +N`, `★ NEW`).
