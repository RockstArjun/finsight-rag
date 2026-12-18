# API Contract: `GET /api/v1/retrieval/corpus`

- **Tag**: `Retrieval`
- **Permission**: `retrieval:read` (`viewer`, `analyst`, `admin`)
- **Security**: `BearerAuth` or `ApiKeyAuth` (plus anonymous `local` dev principal when `AUTH_ENABLED=false`)

## Query Parameters

| Parameter | Type | Default | Constraints | Description |
|---|---|---|---|---|
| `ticker` | `string \| null` | `null` | uppercase normalized | Filter sample chunks by ticker symbol (facet counts remain org-wide). |
| `doc_type` | `string \| null` | `null` | exact match | Filter sample chunks by filing form (`10-K`, `10-Q`, etc.). |
| `chunk_type` | `prose \| table \| null` | `null` | enum | Filter sample chunks by prose vs table chunk type. |
| `limit` | `integer` | `12` | `1 <= limit <= 25` | Maximum sample chunks returned. |

## Response `200 OK`

Returns `CorpusOverviewResponse` (see `data-model.md`). Private chunks (`metadata.visibility == "private"`) are included **only** when `metadata.org_id == principal.org_id`.
