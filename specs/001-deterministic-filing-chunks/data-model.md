# Data Model: Deterministic Filing Chunks

## RawDocument

Input unit already defined in `src/finsight/ingestion/loaders.py`.

- `text`: source element text.
- `element_type`: `prose` or `table`.
- `metadata`: source provenance, including optional `source_file`, `ticker`, `doc_type`, `filing_date`, and `section`.
- Invariant: chunking copies the metadata mapping and never mutates the source mapping.

## Chunk

Dictionary consumed by the existing indexing pipeline.

- `chunk_id`: stable canonical UUID derived from a SHA-256 identity payload, compatible with the current vector-store point-ID contract.
- `text`: prose text or cleaned table serialization.
- `chunk_type`: `prose` or `table`.
- `token_count`: token count of the emitted text.
- `chunk_index`: deterministic position within that chunker output.
- `metadata`: copied source metadata; prose chunks have one section value only.
- Invariant: identical inputs, selected source identity and settings produce identical ordered IDs; changes to those inputs produce different IDs.
