# Module 1 — Advanced Retrieval Engine

**Status:** Implementation and local end-to-end acceptance checks are complete; formal retrieval-quality acceptance still needs reviewed evidence judgments.
**Goal:** make retrieval quality reproducible and explainable before adding more agent complexity.  
**Starting commit:** `b0e4553` — hybrid retrieval prototype.

## 1. Problem we are solving

FinSight now has a vector retriever, a BM25 implementation, RRF fusion, a reranker, and a prototype that compares generated answers. We do not yet have a dependable way to tell whether one retrieval configuration finds more of the evidence required for a financial question. Before adding more techniques, we need a trustworthy corpus contract, judged dataset, retrieval-only runner, and baseline report.

## 2. Current implementation and limitations

These findings come from code inspection. Runtime behavior and data quality still need to be verified.

| Area | Current state | Limitation / risk |
|---|---|---|
| Filing source metadata | Loader derives ticker, form, and filed date from a filename; attaches section and source path | No SEC accession/source URL, report-period start/end, fiscal-year mapping, page/HTML anchor, checksum, or parser version contract. Filename inference is fragile. |
| Evaluation set | 13 JSONL questions with answer text and expected-source hints | Too small for robust conclusions; mostly source-document labels rather than judged supporting evidence IDs/ranks. Some notes indicate expected failure rather than a neutral judgment. |
| Chunk IDs | Prose and tables now use deterministic UUIDs derived from versioned SHA-256 identity payloads containing source metadata, chunk position/type, settings, and content | New IDs satisfy Qdrant's UUID point-ID contract. Existing Qdrant/BM25 points retain their old IDs until a separately planned reindex. |
| Prose chunking | Groups prose chunks by token budget and overlap; now flushes and resets overlap at section boundaries | Oversized elements remain intact. Unit coverage is in place; production corpus section metadata remains `unknown` for the currently indexed snapshot. |
| Table extraction | Table elements become single cleaned text chunks; oversized chunks are flagged | `str(element)` is not a proven structured table representation; headers, units, footnotes, periods, and row relationships may be lost. Oversized tables are not handled specially beyond a flag. |
| Vector retrieval | Qdrant similarity with metadata equality filters | Need to validate schema/index coverage, exact period semantics, filter behavior, and stable corpus/index versioning. Vector size default is configured separately and can drift from the embedding model. |
| BM25 | Tokenizes alphanumeric lowercase words, searches all in-memory chunks, supports exact scalar filters | No phrase/field-aware or numeric normalization; filter semantics are narrower than a financial query filter; index is an in-memory pickle with no manifest/version consistency check. Only load trusted local artifacts because pickle deserialization can execute code. |
| BM25 build | Scrolls all Qdrant points and writes a local pickle | Build must be tied to a snapshot/corpus version; no checks for missing payload fields, duplicate IDs, stale vector/BM25 corpus, or empty-index handling. |
| Ticker detection | Small hard-coded name/ticker dictionary | Limited coverage and ambiguity; an unrecognized or multiple-company query can silently fall back to unfiltered retrieval. It is a prototype, not a reliable entity resolver. |
| Hybrid fusion | Top-k vector and BM25 lists fused by RRF | Need a judged experiment for candidate depth and RRF parameter. Reranker input currently receives only the fused top-k, which may limit recall before reranking. |
| Reranking | CrossEncoder scores the candidates; loaded lazily in prototype | Model/version and runtime need to be recorded; download/startup behavior, CPU cost, and improvement on this corpus are not yet measured. |
| Eval runner | Runs naive and hybrid generation and prints a shortened answer | It does not calculate Recall@k, MRR, NDCG, citation correctness, or save structured per-query results. Generative output confounds retrieval comparisons and adds cost/latency. |
| Tests | `tests/unit/test_chunkers.py` now has 9 offline tests for stable IDs, source/content/config changes, metadata copying, section boundaries, overlap isolation, oversized text, and tables | Filtering, fusion, BM25 persistence/consistency, reranking contracts, and retrieval metrics still need focused automated coverage. `tests/integration/test_retrieval.py` remains a placeholder. |

## 3. Learning objectives

By the end of this module, you should be able to explain and demonstrate:

- How recall, precision, reciprocal rank, and NDCG measure different aspects of search quality.
- Why financial research needs both semantic matching and exact-term matching.
- How metadata filters change the eligible corpus and why period/entity correctness matters.
- How RRF combines rankings without pretending vector and BM25 scores share a scale.
- What a cross-encoder reranker can improve—and what it cannot recover if retrieval misses the evidence.
- Why table structure, units, filing period, and provenance are part of retrieval quality.
- How to reproduce a result and investigate a failed query.

## 4. What we will change

### A. Establish a source and evidence contract

Define canonical metadata before changing retrieval behavior:

- Issuer identity: CIK and normalized ticker (ticker alone is not globally unique over time).
- Filing identity: accession number or stable source URI, form, filing date, report-period start/end, amendment status, source checksum.
- Evidence identity: deterministic evidence/chunk ID, section, location (page or HTML anchor when available), element/table identity, chunk type, parser/chunker version.
- Numeric/table context: row/column labels, units, period labels, signs, and footnote references when extraction supports them.

Keep source identity separate from chunk identity. Build deterministic chunk IDs from stable source identity plus parser/chunker version and evidence location/content identity. Re-ingestion should stage and validate new chunks before replacing the prior source index so a parser failure cannot erase the last usable version.

### B. Create a reviewed dataset

Grow the current 13 examples to 30–50 reviewed questions as an initial benchmark, not a claim of statistical completeness. Include:

- Exact line-item and number lookups.
- Narrative disclosure and section lookup.
- Table/footnote cases.
- Entity and form filtering.
- Fiscal-period disambiguation (including non-calendar fiscal years).
- Multi-period and cross-company comparisons.
- Ambiguous or out-of-corpus questions that should abstain.

Each query should record normalized intent, entity/form/period constraints, query category, required evidence IDs or acceptable source spans, annotation notes, and adjudication status. For multi-hop questions, judge all required evidence units, not just one expected filing. Keep answer reference facts separate from retrieval relevance judgments.

### C. Build a retrieval-only benchmark

Separate retrieval evaluation from answer generation. For each query, save the ranked candidate IDs, ranks, component source/rank (dense/BM25), fusion score, optional rerank score, applied filters, run/config versions, and stage timings. Do not call the generator to measure retrieval quality.

Run controlled configurations against the same corpus snapshot and same query/judgment set:

| Run | Configuration | Question answered |
|---|---|---|
| A | Dense/vector only | Semantic baseline |
| B | BM25 only | Exact-term baseline |
| C | Dense + BM25 + RRF | Does fusion improve evidence recall/rank? |
| D | Hybrid + cross-encoder reranker | Does reranking improve top results without losing required evidence? |
| E | Hybrid/reranker + metadata filters | Does correct scoping reduce entity/period contamination? |

Start with equal candidate depth and a documented RRF constant; then run controlled candidate-depth/`rrf_k` sensitivity checks. Do not tune on the final held-out subset.

### D. Add measures and error analysis

Report per-query results and macro averages for:

- Recall@5 and Recall@10 over judged relevant evidence.
- MRR for the first relevant evidence unit.
- NDCG@10 for graded relevance when annotators can distinguish direct support from partial context.
- Filter correctness/eligible-source checks for ticker, form, and period.
- Retrieval latency by stage and candidate counts.

Keep answer faithfulness, citation correctness, and calculation correctness as later response-pipeline measures; they are not retrieval metrics. For each configuration, include misses, false positives, period/entity confusions, table failures, and examples where the metrics hide a bad result. Set any quality threshold after measuring the baseline and reviewing the errors.

### E. Repair retrieval behavior incrementally

Based on benchmark evidence, address these in order:

1. Metadata and stable identity; correct ingestion defects first.
2. BM25 index build/load validation and corpus-version manifest; replace pickle if a safer portable format is practical.
3. Filter contract shared by dense and sparse retrieval, including entity, form, and period semantics.
4. Retrieval runner, RRF/config logging, result serialization, and metric report.
5. Candidate-depth and reranker quality/latency evaluation.
6. Table-aware parsing and evidence representation.
7. Query rewriting/decomposition, parent-child retrieval, and XBRL fact lookup as separate measured experiments.

The sequence matters: query decomposition and parent-child retrieval should not hide unstable IDs or broken metadata, and a reranker should not be credited for behavior the retrieval evaluation cannot isolate.

## 5. Module boundaries: what we will not build here

- Multi-provider gateway, fallback, token/cost tracking (Module 2).
- Full agent runtime, human approval flow, and persistent state (Module 3).
- Authentication, organizations, RBAC, tenant isolation, and quotas (Module 4).
- Full tracing/dashboard platform (Module 5); Module 1 records enough local timings/configuration to benchmark.
- Redis, queue, cloud deployment, Kubernetes, autoscaling (Module 6).
- Full corrective/self-RAG loops and multiple LLM graders. First establish retrieval and evidence quality.

## 6. Planned repository touchpoints

Likely files to change after the spec is approved:

- `src/finsight/ingestion/loaders.py` — filing identity and metadata extraction.
- `src/finsight/ingestion/chunkers.py` and `pipeline.py` — section boundaries, stable IDs, safe replacement semantics.
- `src/finsight/indexing/vectorstore.py` — metadata/filter contract and corpus version support.
- `src/finsight/indexing/bm25_index.py` — index manifest, validation, and persistence lifecycle.
- `src/finsight/retrieval/entity_extraction.py` and `filters.py` — typed/validated query constraints, with a clear unknown-entity behavior.
- `src/finsight/retrieval/hybrid_retriever.py` and `reranker.py` — candidate-depth/config observability and deterministic ranked output.
- `src/finsight/evaluation/` — retrieval dataset schema, metrics, runner, and report output.
- `data/golden_eval_set.jsonl` or a new `data/evaluation/` layout — reviewed query/evidence records.
- `tests/unit/`, `tests/integration/` — tests for IDs, metadata, filters, fusion, reranking contracts, and metrics.
- `scripts/` — thin build/evaluation entrypoints rather than retrieval implementation logic.

These touchpoints may change after repository exploration. We will review existing uncommitted changes and create the Spec Kit feature spec before editing them.

## 7. Acceptance criteria

Module 1 is complete when:

1. Dataset items have reviewed source/evidence judgments and explicit query categories.
2. Re-ingestion produces stable source/evidence identity and does not drop a previous good index on failure.
3. Dense, BM25, hybrid, reranked, and filtered runs execute on one pinned corpus and return structured per-query results.
4. Recall@5, Recall@10, MRR, and NDCG@10 are computed from relevance judgments; the report includes latency and error slices.
5. At least one table and one multi-period/cross-company case have traceable evidence and documented limitations.
6. Findings explain which configuration works for which query types; no unqualified “best retrieval” claim is made from one aggregate metric.
7. README and module report state what is implemented, what remains incomplete, and how to reproduce the benchmark.

## 8. Spec Kit feature in progress

The first bounded slice is **“Deterministic Filing Chunks”** in `specs/001-deterministic-filing-chunks/`. It defines stable IDs and section-safe chunking, with an executable focused test suite. The spec intentionally does not change persisted indexes or claim a retrieval-quality improvement. Next Module 1 slices should add tests and implementation for typed metadata filters, fusion and BM25 corpus consistency, reranking boundaries, and judged retrieval metrics/benchmark reports.

## 9. Risks and decisions to resolve during specification

- Which exact SEC HTML filings already in `data/raw/` are the first corpus snapshot?
- How will human judgments be recorded and reviewed: acceptable source documents, exact evidence spans, or graded chunks?
- Which source key is authoritative for re-ingestion: CIK + accession number, URL, or checksum-backed identity?
- Which fiscal-period fields can be reliably derived from SEC filing headers/XBRL versus filenames?
- Should the first benchmark include an XBRL facts path, or make it a follow-up experiment after text retrieval baselines?
- Which reranker/model can be used reproducibly in the local environment, and what is the offline behavior if it is unavailable?
- Are all benchmark filings redistributable in the repository? Keep source data out of Git unless distribution rights are confirmed.

## 10. Initial local service and corpus audit — 2026-12-12

This is an infrastructure/corpus smoke check, not a retrieval benchmark.

| Check | Result |
|---|---|
| Docker Compose Qdrant | Healthy after recreating the container from this checkout; initial container had been launched from a different checkout and served an empty storage directory. |
| Qdrant collection | `finsight_filings` loaded successfully from this repo's `data/qdrant_storage`. |
| Qdrant corpus | 10,594 points, 10,594 unique IDs, 1,024 vector dimensions. |
| Raw filing corpus | 72 HTML filings across 8 tickers and 10-K/10-Q forms. |
| Ollama API | Version endpoint responded (`0.33.0`). |
| Embedding model | `bge-m3` generated a 1,024-dimensional query embedding. |
| Generation model | `gemma4:12b-mlx` returned a short deterministic smoke response. |
| BM25 artifact | `data/processed/bm25_index.pkl` loads and contains 8,409 entries. |
| Dense/BM25 identity comparison (original artifact) | 0 shared chunk IDs: all 10,594 current Qdrant IDs are absent from BM25, and all 8,409 BM25 IDs are absent from Qdrant. The original hybrid RRF output therefore cannot be treated as fusion over shared evidence; this is a blocking corpus/index consistency defect. |
| Rebuilt BM25 snapshot | Preserved the original `data/processed/bm25_index.pkl`; built `data/processed/bm25_index.active-qdrant.pkl` from the current Qdrant collection. It contains 10,594 unique IDs, all shared with Qdrant. The file is a local generated artifact, not committed. |
| Metadata coverage | All 10,594 points have ticker, form, filing date, source filename/path, section key, chunk type, and token count. All 10,594 have `section=unknown`; none have `fiscal_year`, `fiscal_quarter`, accession number, page number, or chunk index. |
| Retrieval smoke query | With an AAPL filter and the rebuilt index, a question about Apple FY2024 net sales returned 12 unique candidates; early ranks included product-release prose and an FY2023 chunk, while a table containing 2024 sales appeared at rank 5. This shows why period-aware filtering and judged evidence are needed; it is not a scored quality result. |
| Reranker | Not checked in this smoke run. |

The stale-index mismatch was found before reporting any quality result. The old artifact has been preserved and a separate index snapshot with matching IDs is available for further experiments. At the time of this original audit, the prototype `scripts/hybrid_rag.py` used the stale pickle path; it now defaults to the safe JSON BM25 snapshot and refuses pickle loading through the shared index loader. Next, run dense and sparse retrieval in isolation on the same snapshot, then formalize a reproducible corpus/index manifest and retrieval-only runner. Do not claim a quality improvement from the smoke query.


## 11. Implementation update — 2026-12-12

The second Spec Kit feature (`002-advanced-retrieval-workbench`) now implements stable metadata-aware chunking, table serialization when structured HTML is available, staged source replacement, JSON BM25 snapshots with ID fingerprints, shared filters, dense/sparse/hybrid/reranked modes, deterministic comparison decomposition, parent-context expansion support, retrieval metrics, a retrieval-only runner, FastAPI endpoints, and the React/TypeScript workbench.

Offline verification currently covers 46 Python unit tests and 3 browser-component tests; the React TypeScript check and production build pass. Ruff passes on the changed Module 1/API/evaluation paths; a repository-wide Ruff pass still reports unrelated baseline findings, so that checklist item remains open. The corpus validator and run commands are in the README and feature quickstart. The existing local Qdrant snapshot now has a matching JSON BM25 snapshot (`finsight_filings:00adcbd089e1fe49`): 10,594 dense and sparse IDs match exactly. Live dense, sparse, and hybrid smoke searches returned traceable evidence. A separate metadata-rich v2 re-ingest was started without changing the existing collection; it is partial (3,578 points) and is not active. It can resume with `QDRANT_COLLECTION=finsight_filings_module1_v2 PYTHONPATH=src python scripts/ingest_filings.py --all --no-replace`. The currently indexed corpus also lacks useful fiscal-year/section metadata (the audit above found all section values `unknown`), so metadata-filter utility requires re-ingestion.

**Evaluation limitation:** the 13 legacy seed questions were copied into `data/evaluation/queries.jsonl` with expected-source hints retained as filters/diagnostics. They have zero evidence-ID qrels and are marked unreviewed; Recall@5/10, MRR, and NDCG therefore remain null. No retrieval-quality improvement is claimed. Cross-company decomposition and table support are implemented behavior paths but still need corpus-backed reviewed cases and live integration checks.

At the time of this implementation update, corpus refresh, alignment validation, and live integration checks were still outstanding. See Section 12 for the current results; reviewed evidence judgments and the resulting quality analysis remain outstanding.

## 12. End-to-end verification — 2026-12-12

The earlier partial-reingest status above is historical. All 72 local filing sources are represented in the separate `finsight_filings_module1_v2` collection. A final version audit found 26 filings with legacy parser/chunker payloads from the earlier partial build; those filings were refreshed and all old-version points were removed. The original `finsight_filings` collection and legacy pickle artifacts were not modified.

Rebuilt `data/processed/bm25_index.module1-v2.json` with snapshot ID `finsight_filings_module1_v2:d207f41b63af1996`. Strict validation passed: all 11,712 dense IDs and 11,712 sparse IDs match exactly, and every point uses `sec-html-v3` plus `chunker-v4`. Required payload fields, CIK, fiscal year, and fiscal period each have 100% coverage. Accession number coverage is 0% because the local filing inputs do not expose an accession tag. `section` is present on every point, though 4,714 values remain `unknown`; section-specific filtering should be reviewed further for fallback-parsed filings.

Hardening and race checks now include cross-thread and cross-process same-source ingestion locks, single initialization of the API retrieval stack, atomic BM25 JSON replacement, embedding batches bounded by an 8,000-token budget, and tests that failed embedding stages write no partial Qdrant replacement. Oversized prose is split at tokenizer boundaries; long markdown tables split between rows and repeat their column headers. Comparison retrieval interleaves scoped result lists to retain evidence from every issuer/period scope.

Verification results: 60 offline Python tests passed and 7 service-dependent tests were skipped in the default suite. All 7 live integration tests passed with Qdrant/Ollama and the cached reranker enabled, including dense, sparse, hybrid, reranked, concurrent search, cross-issuer FY2024 retrieval, and table evidence retrieval. The React tests (3), TypeScript checks, and production build pass. Changed Module 1 paths pass Ruff. A broader Ruff run still reports 3 legacy findings in unrelated `src/finsight/graph/build_graph.py`.

The four-mode report in `data/evaluation/reports/latest.json` ran all 13 seed queries in dense, sparse, hybrid, and reranked modes with zero query errors. Median/p95 latency in milliseconds was dense 116/225, sparse 29/52, hybrid 192/365, and reranked 18,520/36,619. Reranking uses bounded CPU inference for stability and is substantially slower than the other modes on this machine. All relevance metrics remain null because all 13 seed queries have `judgment_status=unreviewed` and zero evidence qrels; expected issuer/source hints are not promoted to judgments.

**Retrieval quality remains unscored.** The 13 seed questions still have 0 evidence-ID qrels, so Recall@5/10, MRR, and NDCG remain unavailable. A live search or a successful integration test demonstrates functionality, not relevance quality. Final quality acceptance requires reviewed chunk-level judgments, including the table and comparison questions, followed by the retrieval-only report and error analysis.

## 13. Review workflow and end-to-end app — 2026-12-15

The Evaluation tab now provides the human evidence-review loop: choose a seed query, fetch candidates from the active v2 corpus, assign relevance grades 0–3 and optional notes, save drafts, and explicitly complete the review. Drafts are not used as qrels. A completed review can contain only grade-0 judgments (`reviewed_no_relevant`); metrics correctly remain unavailable unless relevant judgments exist. Run evaluation from the UI and watch the single-flight background job progress across dense, BM25, hybrid, and reranked retrieval. Reports are atomically written under `data/evaluation/reports/`.

The React UI is split into app, shared API/components, and retrieval/evaluation/gateway features. Frontend unit tests include the review and provider workbench flows, with line/statement/branch/function coverage gates documented in the root README. Full validation results are recorded in the completion report for this implementation. The retrieval-quality evidence caveat above still applies until humans have reviewed the seed questions and the benchmark has been analyzed.
