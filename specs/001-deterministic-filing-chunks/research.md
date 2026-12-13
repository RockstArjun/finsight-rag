# Research: Deterministic Filing Chunks

## Decisions

### Use a versioned SHA-256 identity payload formatted as a UUID

- **Decision**: Hash canonical JSON containing a fixed identity version, selected source identity fields, chunk type, position, relevant chunking settings, and exact chunk text; format the first 128 digest bits as a canonical UUID.
- **Rationale**: It is deterministic, standard-library only, source-specific, and makes algorithm/configuration changes explicit. Qdrant accepts UUID point IDs, so formatting also preserves the existing vector-store contract. Including position keeps duplicate identical elements distinct.
- **Alternatives considered**: Random UUIDs (break idempotence); hash text alone (collides for identical passages across sources and repeated positions); mutable database IDs (requires a service/database during chunking).

### Flush prose on section changes

- **Decision**: Treat section changes as hard chunk boundaries and reset overlap at the boundary.
- **Rationale**: A chunk attributed to one section must not include evidence from another section, and section labels drive retrieval filters/citations.
- **Alternatives considered**: Keep mixed-section chunks with a generic label (loses citation precision); duplicate section boundary text into adjacent chunks (risks wrong attribution).

### Keep index migration out of scope

- **Decision**: Change newly generated chunks only; preserve current Qdrant and BM25 artifacts.
- **Rationale**: A reindex can be destructive and requires a separate migration/validation plan, especially because the active BM25 artifact and current Qdrant snapshot differ.
- **Alternatives considered**: Rewrite indexes immediately (unsafe without a verified rollback and evaluation baseline).

## Unknowns Resolved

- Test framework is pytest (`pyproject.toml` already configures `tests`).
- Offline test requirement is satisfied by testing chunkers with `RawDocument` fixtures; no loader invocation is needed.
- Existing chunk metadata uses `source_file`, `ticker`, `doc_type`, `filing_date`, and `section`.
