"""
CLI-callable entrypoint that builds/refreshes both the vector store and the
BM25 index from data/processed chunks. Called by scripts/ingest_filings.py
after chunking completes.
"""


def build_indexes(chunks_path: str) -> None:
    raise NotImplementedError
