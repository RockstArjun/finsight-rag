# Data Model: Educational Corpus Inspector & Compare Metrics

## Backend Entities (`src/finsight/api/schemas.py`)

### `CorpusFacetCount`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `value` | `str` | required | Distinct facet value (e.g., `AAPL`, `10-K`, `prose`, `table`). |
| `count` | `int` | `>= 0` | Number of visible chunks matching this facet value. |

### `CorpusChunkSample`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `chunk_id` | `str` | required | Deterministic filing or private-doc chunk identifier. |
| `text_preview` | `str` | truncated `<= 420` chars | Human-readable preview of chunk contents. |
| `token_estimate` | `int` | `>= 0` | Approximate whitespace/word token count. |
| `chunk_type` | `Literal["prose", "table"]` | inferred from metadata/content | Indicates prose paragraph vs structured financial table chunk. |
| `metadata` | `dict[str, Any]` | sanitized | Filing metadata (`ticker`, `doc_type`, `fiscal_year`, `section`, `source_file`, `visibility`). |

### `CorpusOverviewResponse`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `status` | `Literal["ok", "empty", "unavailable"]` | required | Availability of the active aligned snapshot. |
| `snapshot_id` | `str | None` | nullable | Active aligned corpus snapshot ID. |
| `total_chunks` | `int` | `>= 0` | Total chunks visible to caller organization. |
| `tickers` | `list[CorpusFacetCount]` | sorted desc by count | Visible ticker breakdown. |
| `doc_types` | `list[CorpusFacetCount]` | sorted desc by count | Visible filing form breakdown (`10-K`, `10-Q`, `PRIVATE_FILING`, etc.). |
| `chunk_types` | `list[CorpusFacetCount]` | sorted desc by count | `prose` vs `table` chunk breakdown. |
| `sample_chunks` | `list[CorpusChunkSample]` | `<= limit` (`1..25`) | Filtered chunk previews respecting tenant visibility. |
