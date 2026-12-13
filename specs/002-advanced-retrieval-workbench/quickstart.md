# Quickstart: Retrieval Lab and Evidence Dashboard

## Prerequisites

- Python 3.11+ with `requirements.txt` installed; Node.js 20.19+ (or 22.12+) and npm.
- Qdrant and Ollama running for live search. Offline tests and the frontend build do not require either service.
- A reranker model download/cache only for the reranked mode.

## Build and validate the sparse snapshot

The command writes a JSON snapshot and never loads or replaces legacy pickle files.

```bash
PYTHONPATH=src python scripts/build_bm25.py --collection finsight_filings --output data/processed/bm25_index.json
PYTHONPATH=src python scripts/validate_corpus.py --collection finsight_filings --bm25 data/processed/bm25_index.json
```

Proceed with hybrid evaluation only when the validator reports `alignment.aligned: true`. Add `--strict-fiscal-period` to fail if fiscal-year metadata is incomplete. To build the metadata-rich corpus in a new collection without altering the existing one, set `QDRANT_COLLECTION=finsight_filings_module1_v2` and run `PYTHONPATH=src python scripts/ingest_filings.py --all`. If interrupted, resume successful-file-skipping with `--all --no-replace`, then build and validate that collection’s BM25 JSON snapshot.

## Run API and UI

```bash
# Terminal 1
PYTHONPATH=src uvicorn finsight.api.main:app --reload --port 8000

# Terminal 2
cd web && npm ci && npm run dev
```

Open the Vite URL printed by npm. The browser proxies `/api` to `http://localhost:8000`; configure `VITE_PROXY_TARGET` to change it. Configure `QDRANT_URL`, `QDRANT_COLLECTION`, `BM25_INDEX_PATH`, `OLLAMA_BASE_URL`, and `CORS_ORIGINS` in `.env` for other local setups.

## Run retrieval-only evaluation

```bash
QDRANT_COLLECTION=finsight_filings_module1_v2 BM25_INDEX_PATH=data/processed/bm25_index.module1-v2.json PYTHONPATH=src python scripts/run_eval.py --dataset data/evaluation/queries.jsonl --output data/evaluation/reports/latest.json --modes dense sparse hybrid reranked
```

The runner never invokes generation. It writes ranked candidates, mode, filters, timings, errors and the pinned snapshot. The current dataset intentionally has empty evidence qrels, so relevance metrics are null. Add reviewed chunk-ID grades to the query `qrels` mapping to score a query; source-level expected ticker/form hints are not qrels.

## Verify offline and live paths

```bash
PYTHONPATH=src pytest -q tests/unit tests/integration
cd web && npm test && npm run typecheck && npm run build
```

Integration tests are skipped by default. After Qdrant, Ollama and an aligned JSON BM25 snapshot are ready, set `QDRANT_COLLECTION=finsight_filings_module1_v2 BM25_INDEX_PATH=data/processed/bm25_index.module1-v2.json FINSIGHT_RUN_INTEGRATION=1` when running pytest. Add `FINSIGHT_RUN_RERANKER_INTEGRATION=1` to exercise the optional locally cached cross-encoder.
