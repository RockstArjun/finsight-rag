# API Contract: `GET /api/v1/evaluation/report`

- **Auth & Permission**: Requires valid principal with `evaluation:read` permission (when `AUTH_ENABLED=true`).
- **Purpose**: Return aggregate retrieval benchmarks, latency statistics, and compact per-query metrics for visual exploration without transmitting multi-megabyte passage text arrays.

## Response `200 OK`

```json
{
  "status": "complete",
  "dataset_version": "seed-v1",
  "snapshot_id": "finsight_filings_v2:d207f41b63af1996",
  "coverage": {
    "queries": 13,
    "judged_queries": 13,
    "evidence_judgments": 219
  },
  "metrics": {
    "eligible_queries": 11,
    "unjudged_queries": 2,
    "recall@5": 0.4096,
    "recall@10": 0.7267,
    "mrr": 0.7273,
    "ndcg@10": 0.4391
  },
  "caveats": [
    "Only evidence-judged queries contribute to relevance metrics."
  ],
  "runs": [
    {
      "mode": "dense",
      "metrics": {
        "eligible_queries": 11,
        "unjudged_queries": 2,
        "recall@5": 0.4096,
        "recall@10": 0.7267,
        "mrr": 0.7273,
        "ndcg@10": 0.4391
      },
      "median_latency_ms": 111.2,
      "p95_latency_ms": 351.11,
      "error_count": 0,
      "queries": [
        {
          "query_id": "eval_001",
          "question": "What was Apple total net sales in FY2024 vs FY2023?",
          "judgment_status": "reviewed_evidence",
          "filters": { "ticker": "AAPL", "form_type": "10-K" },
          "latency_ms": 351.11,
          "error": null,
          "metrics": {
            "recall@5": 0.75,
            "recall@10": 1.0,
            "mrr": 1.0,
            "ndcg@10": 0.6013
          },
          "result_count": 24
        }
      ]
    }
  ]
}
```

## Fallback When Not Yet Run (`200 OK`)

```json
{
  "status": "not_run",
  "dataset_version": "seed-v1",
  "snapshot_id": null,
  "coverage": { "queries": 13, "judged_queries": 0, "evidence_judgments": 0 },
  "metrics": { "recall@5": null, "recall@10": null, "mrr": null, "ndcg@10": null },
  "caveats": ["..."],
  "runs": []
}
```
