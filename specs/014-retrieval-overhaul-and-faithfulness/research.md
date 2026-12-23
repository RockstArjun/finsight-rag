# Research & Benchmark Failure Analysis for Spec 014

## Why These Four Upgrades Were Prioritized

Inspecting the 4-mode benchmark recorded on snapshot `finsight_filings_module1_v2:d207f41b63af1996` (13 queries, 219 passage qrels) in `docs/guides/ADVANCED_RETRIEVAL.md` Section 14 revealed three root causes limiting retrieval quality & latency:

1. **Exact `section` Filter Mismatch (`eval_007` = `0.00` in all 4 modes)**
   - Benchmark queries specify `"Item 7 - Management's Discussion and Analysis"` (ASCII `'`), whereas HTML ingestion truncated headers at 70 characters with Unicode right-single-quote (`\u2019`): `"Item 7 - Management’s Discussion and Analysis of Financial Condition "`.
   - Solution: Normalize apostrophes/case/trailing punctuation and match canonical `Item <code_letter>` prefixes identically in BM25 and in a tenant-safe Qdrant fallback.
2. **Equal-Weight `rrf_k=60` Degraded Hybrid Recall (`0.5063` vs. `0.7267` Dense)**
   - In SEC tables (`eval_011`), MSFT's income statement reads `"Total revenue"` without repeating `"Microsoft"`. BM25 returned `0.00`, while Dense `bge-m3` scored `0.80` Recall@10. Equal 1:1 RRF diluted strong dense matches against noisy sparse hits.
   - Solution: Apply domain query expansion (`expand_financial_query`) on sparse BM25 + weight Dense (`1.45`) over Sparse (`0.55`) with sharper `rrf_k=40`.
3. **CPU Cross-Encoder Bottleneck (~58s median, ~118s p95) & Markdown Pipe Sensitivity**
   - `eval_005` dropped from `1.00` (`dense`) to `0.25` (`reranked`) because raw Markdown table separators (`|---|---|`) confuse prose-biased scoring, and running PyTorch `bge-reranker-v2-m3` over 24 chunks twice for comparison queries took >118 seconds.
   - Solution: Normalize tables before scoring and introduce `FastTableAwareScorer` (`fast_table_aware`, pool limit `16`) cutting reranking latency to `< 10 ms` locally while preserving the PyTorch cross-encoder as a configurable option (`RERANKER_BACKEND=cross_encoder`).
4. **Closing the Generation Audit Gap**
   - Checking `[ID chunk_id]` syntax alone catches fabricated IDs, not numeric hallucinations under a valid citation. Pairing deterministic sentence/number extraction with table-scale detection (`in millions` / `in billions`) provides fast, zero-LLM-judge faithfulness verification suitable for both runtime spans and CI gates.
