# Implementation Plan: Retrieval Lab and Evidence Dashboard

**Branch**: `codex/module-1-retrieval-foundation` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Complete Module 1 retrieval engine and a TypeScript/React demonstration frontend.

## Summary

Complete the current retrieval prototypes as an auditable retrieval service: metadata-rich chunking, staged source replacement, versioned BM25 persistence and corpus validation, shared filters, dense/sparse/hybrid/reranked search, query decomposition/context expansion, retrieval-only metrics and reports. Expose this through a versioned FastAPI contract and a Vite + React + TypeScript Retrieval Lab. Keep existing Qdrant and pickle artifacts unchanged; new builds are explicit and versioned.

## Technical Context

**Language/Version**: Python 3.11+; TypeScript 5.x; Node 20.19+ or 22.12+
**Primary Dependencies**: Existing FastAPI, Qdrant client, rank-bm25, Ollama embeddings, sentence-transformers; React + Vite + Vitest
**Storage**: Qdrant; versioned BM25 JSON snapshots and JSONL evaluation/report files
**Testing**: pytest + fake service dependencies; Vitest + React Testing Library; optional Qdrant/Ollama integration checks
**Target Platform**: Local developer machine/browser; deployable static client + FastAPI separately
**Project Type**: Python API/service plus TypeScript single-page frontend
**Performance Goals**: Search response reports stage timings; UI provides immediate loading/error feedback; benchmark measures p50/p95 rather than claiming unmeasured SLOs
**Constraints**: Preserve current data artifacts; no public auth/tenant deployment; missing reranker is an explicit mode error; no quality claim for unjudged queries
**Scale/Scope**: Current 72 filing source corpus and ~10k indexed chunks; initial 13 legacy questions with source-level judgments, evidence-level labels added only when reviewed

## Constitution Check

- Evidence-grounded answers: pass; return exact evidence and provenance; query UI never fabricates unavailable content.
- Testable retrieval quality: pass; unit/evaluation fixtures cover ranking and relevance metrics.
- Secure document boundaries: pass; local demo only; no new tenant/auth behavior or secrets exposed in the browser.
- Provider/storage boundaries: pass; use existing vector-store and model wrappers.
- Observable/recoverable workflows: pass; trace mode/config/stage timings and stage replacement before stale-ID deletion.
- Small, reviewable increments: pass when phases are delivered in dependency order and existing data is preserved.

## Architecture and Decisions

### Ingestion and corpus snapshots

Extract SEC DEI identity tags (CIK, fiscal year focus, fiscal period focus, report period, amendment flag when present), accession number when supplied by source, source checksum, and parser/chunker version. Detect Item headings across recognized HTML text elements. Serialize structured HTML tables to markdown with row and column headers when available; retain fallback text plus an extraction warning. Stage chunks and embeddings before deleting only stale IDs for that source. Add a corpus validator that checks unique IDs, required payload coverage, and dense/sparse ID equality. New artifacts use explicit versioned names and JSON manifests; legacy pickle files are not silently deserialized by the new runtime.

### Retrieval and evaluation

Normalize filter input once and translate the same scalar/list/range constraints for Qdrant and BM25. Support dense, BM25, RRF hybrid, and cross-encoder reranked modes with configurable candidate depth. RRF emits deterministic ties and per-source ranks. Deterministically decompose common multi-ticker/multi-fiscal-period comparisons into constrained subqueries, merge evidence, and optionally expand adjacent/parent context while preserving each child's ID. A retrieval evaluator reads validated JSONL queries and graded qrels, runs retrieval without generation, and writes structured records/metrics. The legacy 13 questions are source-level seeds; they remain marked at their existing judgment level and do not count as evidence-judged until exact evidence IDs are reviewed.

### API and frontend

FastAPI exposes `/api/v1/health`, `/api/v1/retrieval/search`, `/api/v1/evaluation/status`, and `/api/v1/evaluation/report`. The response contract is typed, validated, and does not leak document-store internals. The browser UI is a Vite/React/TypeScript app in `web/`, with a research-terminal layout: left navigation, corpus/service status, query + mode/filter controls, evidence result cards, and benchmark metric/coverage view. Vite proxies `/api` to the local FastAPI server in development. Production static hosting can be configured separately; no cloud provider is selected in this feature.

## Project Structure

```text
src/finsight/ingestion/{loaders.py,chunkers.py,pipeline.py}
src/finsight/indexing/{vectorstore.py,bm25_index.py}
src/finsight/retrieval/{filters.py,entity_extraction.py,hybrid_retriever.py,reranker.py}
src/finsight/evaluation/{dataset.py,metrics.py,runner.py,report.py}
src/finsight/api/{routes.py,schemas.py,services.py,main.py}
scripts/{build_bm25.py,run_eval.py,validate_corpus.py}
data/evaluation/{queries.jsonl,qrels.jsonl,reports/}
web/{src,tests,package.json,vite.config.ts,tsconfig.json}
tests/{unit,integration}/
specs/002-advanced-retrieval-workbench/
```

**Structure Decision**: Keep the existing Python `src/finsight` package. Add a standalone `web/` client instead of extending the Streamlit placeholder; retain Streamlit only until the React client is demonstrably complete, then document it as legacy.

## Risks

- Current Qdrant metadata has `section=unknown` and no fiscal period fields; a new snapshot must be built before period filtering can be demonstrated against live data.
- The current 13-query set is not a human-adjudicated chunk-level benchmark. This plan makes that limitation visible and does not manufacture relevance judgments.
- Full HTML parser coverage varies across SEC filings; malformed tables keep source text and extraction warnings rather than being dropped.
- The reranker may not be locally cached and can require downloading model weights; non-reranked modes remain operational.
- `pickle` is unsafe for untrusted artifacts. The new workflow uses JSON and treats legacy conversion as an explicit operator action.

## Complexity Tracking

No constitution violations.
