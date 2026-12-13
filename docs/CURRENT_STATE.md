# Current Repository Assessment

This document separates implemented components from intended design. It is a code-reading assessment, not a complete runtime audit. The detailed findings below predate the Module 1 and Module 2 implementation work; use the linked module guides for the current scoped status and verification results.

## Recent module status

- **Module 1 — Advanced Retrieval:** implemented; see [module guide](modules/MODULE_1_ADVANCED_RETRIEVAL.md) for its tested scope and limitations.
- **Module 2 — Multi-Provider AI Gateway:** implemented; Ollama is the local default, with optional OpenAI, Anthropic, and Gemini adapters. See [module guide](modules/MODULE_2_MULTI_PROVIDER_GATEWAY.md).

## Present in the repository

- Python package under `src/finsight/` with ingestion, indexing, retrieval, agent/graph, API, evaluation, tool, and utility modules.
- SEC HTML filing loader, prose/table chunkers, Qdrant vector-store wrapper, embedding adapter, BM25 index, hybrid fusion, and cross-encoder reranker.
- Streamlit UI, scripts, configuration, Docker Compose for Qdrant, and a 13-item JSONL evaluation set.
- Some unit/integration/e2e test directories.

## Known incomplete or risky areas from code inspection

- LangGraph node construction, graph wiring, conditional routes, API query handler, citation formatter, conversation persistence, and evaluation methods contain `NotImplementedError` or TODO placeholders.
- Several test files are placeholders; the evaluation runner currently prints examples rather than producing a metric report.
- The golden set is useful as a starting point but small; it contains expected-source metadata that must be reconciled with actual ingested chunk metadata.
- Chunkers currently generate random UUIDs despite ingestion documentation describing deterministic identifiers. Re-ingestion currently deletes the prior source before rebuilding it, so a failed run can remove the previous indexed copy.
- Filing metadata parsing and loader fields should be audited against actual SEC filing data. Fiscal year, fiscal period, source URL/accession, page/section/location, and table structure need an explicit contract.
- BM25 persistence uses Python pickle. Treat index files as trusted local artifacts only; do not load untrusted pickle files.
- The current Compose configuration uses a floating Qdrant `latest` image and exposes ports locally; deployment hardening and version pinning belong in the infrastructure module.
- README quickstart references `.env.example` and paths/commands that need verification against current code before being relied upon.

## Working tree note

At the time this assessment was written, retrieval/evaluation scripts and source files had uncommitted changes. Those changes are not part of this documentation assessment and must be reviewed separately before implementation begins.

## Status vocabulary

- **Implemented:** code exists; does not imply validated production behavior.
- **Partial:** some components exist but a complete user path or evidence is missing.
- **Planned:** described in docs but not implemented or not verified.

| Capability | Assessment |
|---|---|
| Filing ingestion | Partial; HTML path exists, metadata/provenance needs validation |
| Vector retrieval | Implemented component; quality and filtering need benchmark validation |
| BM25 + hybrid fusion | Implemented components; persistence/filter consistency need validation |
| Reranking | Implemented component; evaluate quality and runtime cost |
| Query decomposition/parent-child | Planned/partial; not proven end-to-end |
| LangGraph workflow | Planned; core wiring contains placeholders |
| API | Partial; endpoint contains placeholder |
| Citation validation | Planned; formatter contains placeholder |
| Evaluation | Partial; small dataset, metric runner incomplete |
| Multi-provider gateway | Implemented and tested within Module 2 scope; cloud live calls remain opt-in |
| Multi-tenant security | Planned |
| Observability | Planned/partial; metrics stub exists |
| Production deployment | Planned; local Qdrant Compose only |
