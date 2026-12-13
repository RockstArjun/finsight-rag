# Research: Retrieval Lab and Evidence Dashboard

## Decisions

### Keep dense and sparse indexes snapshot-aligned

- **Decision**: Persist new sparse snapshots with JSON documents plus a manifest containing format version, build timestamp, count, unique-ID fingerprint, embedding collection name, and config fingerprint. Validate IDs before use in hybrid mode.
- **Rationale**: The current legacy BM25 and Qdrant IDs do not overlap. A matching fingerprint prevents invalid RRF comparisons and avoids unsafe pickle loading in the new path.
- **Alternatives considered**: Continue loading arbitrary local pickle files (unsafe and no consistency proof); silently intersect candidates (hides missing corpus data).

### Stage source updates before stale-ID cleanup

- **Decision**: Parse and chunk first, snapshot old IDs, embed/upsert new chunks, then delete only old IDs absent from the successful replacement.
- **Rationale**: A parse or embedding failure must not remove the last usable source index.
- **Alternatives considered**: Delete then rebuild (current unsafe behavior); delete by source after upsert (would also delete replacements).

### Restrict evaluation claims to judgment coverage

- **Decision**: Support graded evidence qrels and preserve the existing expected-source seeds as source-level judgments. Exclude unjudged queries from relevance metrics and report judgment coverage.
- **Rationale**: The current 13 questions lack stable evidence IDs and are not human-adjudicated at chunk level.
- **Alternatives considered**: Treat all retrieved chunks from the expected filing as relevant (inflates recall and is not an evidence judgment).

### Use a focused React research workbench

- **Decision**: Add a Vite/React/TypeScript client under `web/` and keep FastAPI as the API boundary.
- **Rationale**: Vite provides an official React TypeScript template; a separate static client is straightforward to develop and showcase. React's official docs support TypeScript through typed component and hook APIs.
- **Alternatives considered**: Expand the existing Streamlit placeholder (does not satisfy the requested TypeScript/React stack); build a new full-stack framework not needed for a local portfolio dashboard.

### Keep local operation and explicit service failure

- **Decision**: Build service dependencies lazily for API routes, surface service status, and return explicit errors for missing Qdrant/Ollama/reranker dependencies.
- **Rationale**: The frontend should remain buildable and tests should work without local AI services.
- **Alternatives considered**: Construct all models at API import time (breaks offline tests and makes health checks depend on reranker downloads).

## References

- Vite official guide: https://vite.dev/guide/ (lists the `react-ts` template and current Node compatibility).
- React official TypeScript guide: https://react.dev/learn/typescript.
