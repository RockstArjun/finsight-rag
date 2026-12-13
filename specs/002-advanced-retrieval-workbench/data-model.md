# Data Model: Retrieval Lab and Evidence Dashboard

## EvidenceChunk

- `chunk_id`: canonical UUID derived from versioned deterministic identity data.
- `text`, `chunk_type`, `chunk_index`, `token_count`.
- `ticker`, `cik`, `doc_type`, `filing_date`, `fiscal_year`, `fiscal_period`, `report_period_end`, `accession_number`, `source_file`, `source_checksum`.
- `section`, optional `parent_id`, optional `location`, `parser_version`, `chunker_version`, optional `extraction_warning`.
- Constraints: chunk ID unique per corpus snapshot; fiscal year/period nullable when source tags are absent; metadata maps are copied rather than mutated.

## CorpusManifest

- `schema_version`, `snapshot_id`, `collection_name`, `embedding_model`, `embedding_dimensions`, `created_at`, `chunk_count`, `unique_id_count`, `id_fingerprint`, `bm25_format_version`, `source_manifest`.
- Constraints: `chunk_count == unique_id_count` for promotion; sparse and dense ID fingerprints match for hybrid evaluation.

## EvaluationQuery and Qrel

- Query: `id`, `question`, `category`, `filters`, `judgment_status`, `notes`.
- Qrel: `query_id`, `evidence_id`, integer `relevance` (0 through 3), optional `annotator`, optional `rationale`.
- Constraints: relevance is nonnegative; only queries with one or more adjudicated relevant evidence IDs count toward evidence-level metrics; unjudged queries are reported separately.

## RetrievalResult and RunReport

- Result: `chunk_id`, `rank`, `text`, `metadata`, `dense_rank`, `sparse_rank`, `dense_score`, `sparse_score`, `fused_score`, optional `rerank_score`.
- Run: `run_id`, `query_id`, `mode`, `snapshot_id`, `dataset_version`, `filters`, `config`, `stage_latency_ms`, `status`, `error`, `results`.
- Aggregate: eligible/unjudged counts, macro Recall@5/10, MRR, NDCG@10, per-query metrics, error slices, and caveats.
