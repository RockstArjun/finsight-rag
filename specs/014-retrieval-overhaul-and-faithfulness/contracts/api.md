# API Contracts: Spec 014

## New Endpoints

### 1. `POST /api/v1/evaluation/faithfulness`
- **Permission:** `evaluation:read`
- **Request:**
  ```json
  {
    "answer": "Apple's FY2024 net sales reached $391.0B [ID aapl-net-sales].",
    "evidence": [
      {
        "chunk_id": "aapl-net-sales",
        "text": "| Total net sales (in millions) | $ 391,035 |",
        "metadata": { "ticker": "AAPL", "fiscal_year": 2024 }
      }
    ]
  }
  ```
- **Response (`200 OK`):** `FaithfulnessResponse` containing `faithfulness_score`, `numeric_accuracy`, `citation_coverage`, `supported_claim_count`, `unsupported_claim_count`, `numeric_mismatch_count`, `total_claim_count`, `abstention_detected`, `valid_citation_count`, `invalid_citation_count`, `unknown_ids`, `hallucinated_numbers`, and `claims`.

### 2. `GET /api/v1/retrieval/cache/stats`
- **Permission:** `retrieval:read`
- **Response (`200 OK`):** `RetrievalCacheStatsResponse` (`enabled`, `backend`, `hits`, `misses`, `hit_rate`, `embedding_hits`, `embedding_misses`, `search_hits`, `search_misses`, `estimated_ms_saved`, `entries`).

## Additive Fields on Existing Endpoints
- `POST /api/v1/retrieval/search` (`SearchResponse`): adds `cache_hit: bool = false`.
- `GET /api/v1/health` (`HealthResponse`): adds `retrieval_cache: RetrievalCacheStatsResponse | null`.
