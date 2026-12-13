"""
End-to-end ingestion pipeline: load -> extract metadata -> chunk -> embed ->
upsert into the vector store and the BM25 index. Idempotent: re-running on
an already-ingested filing should upsert, not duplicate (use a deterministic
chunk_id = hash(ticker, doc_type, fiscal_period, section, chunk_index)).
"""

import fcntl
import hashlib
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

import structlog

from finsight.indexing.embeddings import get_embedder
from finsight.indexing.vectorstore import VectorStore
from finsight.ingestion.chunkers import ProseChunker, TableChunker
from finsight.ingestion.loaders import SECFilingLoader

log = structlog.get_logger()


@contextmanager
def _source_ingestion_lock(source_file: str):
    """Serialize refreshes for one source across threads and local processes."""
    lock_dir = Path(tempfile.gettempdir()) / "finsight-rag-ingestion-locks"
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_name = hashlib.sha256(source_file.encode("utf-8")).hexdigest() + ".lock"
    with (lock_dir / lock_name).open("a") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)

def build_vectorstore() -> VectorStore:
    embedder = get_embedder(
        model=os.getenv("EMBEDDING_MODEL", "bge-m3"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    )
    return VectorStore(
        url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        collection=os.getenv("QDRANT_COLLECTION", "finsight_filings"),
        embedder=embedder,
        vector_dim=int(os.getenv("QDRANT_VECTOR_DIM", "1024")),
    )

def ingest_file(file_path: str, vector_store: VectorStore | None = None, force: bool = True) -> dict:
    """
    Runs one filing through the full pipeline: load -> chunk -> embed -> upsert.
    Returns a summary dict with counts, so callers/scripts can log progress.
    """
    source_file = Path(file_path).name
    with _source_ingestion_lock(source_file):
        return _ingest_file_locked(file_path, vector_store, force, source_file)


def _ingest_file_locked(
    file_path: str, vector_store: VectorStore | None, force: bool, source_file: str
) -> dict:
    vector_store = vector_store or build_vectorstore()
    existing_count = vector_store.count_by_source_file(source_file)
    if existing_count > 0 and not force:
        log.warning(
            "file_already_ingested_skipping",
            file=source_file,
            existing_vectors=existing_count,
        )
        return {
            "file": source_file,
            "skipped": True,
            "existing_vectors": existing_count,
        }

    # Stage and validate the complete replacement before touching existing IDs.
    loader = SECFilingLoader()
    docs = loader.load(file_path)

    prose_chunks = ProseChunker().split(docs)
    table_chunks = TableChunker().split(docs)
    all_chunks = prose_chunks + table_chunks
    if not all_chunks:
        raise ValueError(f"No chunks extracted from {source_file}; previous indexed source was retained")

    old_ids = vector_store.ids_by_source_file(source_file) if existing_count else []
    upserted = vector_store.upsert(all_chunks)
    if upserted != len(all_chunks):
        raise RuntimeError(
            f"Expected {len(all_chunks)} upserts for {source_file}, received {upserted}; "
            "previous source IDs were retained"
        )

    new_ids = {chunk["chunk_id"] for chunk in all_chunks}
    stale_ids = sorted(set(old_ids) - new_ids)
    deleted = vector_store.delete_ids(stale_ids) if stale_ids else 0

    summary = {
        "file": Path(file_path).name,
        "elements_loaded": len(docs),
        "prose_chunks": len(prose_chunks),
        "table_chunks": len(table_chunks),
        "vectors_upserted": upserted,
        "stale_vectors_deleted": deleted,
    }
    log.info("file_ingested", **summary)
    return summary

def run_ingestion(
    source_dir: str = "data/raw",
    ticker: str | None = None,
    form: str | None = None,
    force: bool = True,
) -> list[dict]:
    """
    Ingests every matching .html filing in source_dir.
    Filters by ticker/form if provided. If neither is provided, ingests
    every filing found (this is what --all triggers).
    """
    vector_store = build_vectorstore()
    source_path = Path(source_dir)

    files = sorted(source_path.glob("*.html"))
    if ticker:
        files = [f for f in files if f.name.startswith(f"{ticker}_")]
    if form:
        files = [f for f in files if f"_{form}_" in f.name]

    if not files:
        log.warning("no_matching_files", source_dir=source_dir, ticker=ticker, form=form)
        return []

    results = []
    for file_path in files:
        try:
            summary = ingest_file(str(file_path), vector_store, force=force)
            results.append(summary)
        except Exception as e:  # noqa: BLE001 - isolate failures per filing and continue the batch.
            log.error("ingestion_failed", file=file_path.name, error=str(e))
            results.append({"file": file_path.name, "error": str(e)})

    return results
