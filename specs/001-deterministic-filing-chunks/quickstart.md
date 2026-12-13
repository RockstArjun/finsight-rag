# Quickstart: Deterministic Filing Chunks

## Prerequisites

- Python 3.11+
- Project dependencies installed (`pip install -r requirements.txt`)
- No running Docker, Qdrant, Ollama, or network access required

## Validate

Run the focused suite:

```bash
PYTHONPATH=src pytest -q tests/unit/test_chunkers.py
```

Expected: all tests pass, covering deterministic prose/table IDs, source/content/config sensitivity, metadata copying, section boundaries, overlap isolation, oversized prose retention, and empty input.

Run the full unit suite:

```bash
PYTHONPATH=src pytest -q tests/unit
```

This guide validates chunk generation only. Reindexing persisted vector/BM25 artifacts is a separate migration and is intentionally excluded.
