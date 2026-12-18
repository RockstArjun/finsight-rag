# Data Model: Evaluation Learning Lab

## 1. Compact Backend Report Structures (`src/finsight/api/`)

### `EvaluationRunQuerySummary` (inside `runs[].queries[]`)
| Field | Type | Description |
|---|---|---|
| `query_id` | `str` | Query identifier (`eval_001`..`eval_013`) |
| `question` | `str` | Natural-language financial benchmark prompt |
| `judgment_status` | `str` | `reviewed_evidence`, `reviewed_no_relevant`, `in_progress`, or `unreviewed_source_level_seed` |
| `filters` | `dict[str, Any]` | Metadata filter scope applied during evaluation |
| `latency_ms` | `float \| None` | Measured end-to-end query latency in milliseconds |
| `error` | `str \| None` | Error string if query failed (e.g., offline embedding provider) |
| `metrics` | `dict[str, float \| None]` | Computed `recall@5`, `recall@10`, `mrr`, `ndcg@10` |
| `result_count` | `int` | Number of candidate passages returned for this run |

*(Raw multi-kilobyte `results[]` passage texts and `candidate_ids[]` are omitted over HTTP.)*

### `EvaluationRunSummary` (each element in `EvaluationReport.runs`)
| Field | Type | Description |
|---|---|---|
| `mode` | `str` | `dense`, `sparse`, `hybrid`, or `reranked` |
| `metrics` | `dict[str, float \| int \| None]` | Aggregate metrics plus `eligible_queries` and `unjudged_queries` |
| `median_latency_ms` | `float \| None` | Median query latency (50th percentile) across queries in this run |
| `p95_latency_ms` | `float \| None` | 95th percentile query latency across queries in this run |
| `error_count` | `int` | Count of queries with non-null `error` |
| `queries` | `list[EvaluationRunQuerySummary]` | Per-query metric & latency breakdown |

### `EvaluationReport` Additions
- `snapshot_id: str | None = None` — Corpus/index snapshot recorded inside `latest.json`.

---

## 2. Interactive Playground State (`web/src/features/evaluation/metricsMath.ts`)

### `RelevanceGrade`
`0 | 1 | 2 | 3` (`0 = Not relevant`, `1 = Context`, `2 = Partial support`, `3 = Direct answer`)

### `PlaygroundSlot`
```ts
export type PlaygroundSlot = {
  id: string
  title: string
  source: string
  grade: RelevanceGrade
}
```

### `DcgTerm`
```ts
export type DcgTerm = {
  rank: number
  grade: number
  numerator: number // 2^grade - 1
  discount: number // log2(rank + 1)
  contribution: number // numerator / discount
}
```

### `PlaygroundBreakdown`
- `recallAt5: number | null`
- `mrr: number | null`
- `ndcgAt5: number | null`
- `foundRelevant: number`
- `effectiveTotalRelevant: number`
- `firstRelevantRank: number | null`
- `dcg: number`
- `idcg: number`
- `dcgTerms: DcgTerm[]`
- `idcgTerms: DcgTerm[]`
