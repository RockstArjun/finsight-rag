import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from finsight.indexing.bm25_index import BM25Index


def chunks():
    return [
        {
            "chunk_id": "00000000-0000-5000-8000-000000000001",
            "text": "Apple reported net sales of 391035 million in fiscal year 2024.",
            "metadata": {"ticker": "AAPL", "doc_type": "10-K", "fiscal_year": "2024"},
        },
        {
            "chunk_id": "00000000-0000-5000-8000-000000000002",
            "text": "Microsoft research and development expense increased.",
            "metadata": {"ticker": "MSFT", "doc_type": "10-K", "fiscal_year": "2024"},
        },
        {
            "chunk_id": "00000000-0000-5000-8000-000000000003",
            "text": "Nvidia reported operating cash flow for its annual filing.",
            "metadata": {"ticker": "NVDA", "doc_type": "10-K", "fiscal_year": "2024"},
        },
    ]


def test_search_filters_lists_and_range_fields():
    index = BM25Index()
    index.build(chunks())

    results = index.search(
        "net sales 391035",
        filters={"ticker": ["AAPL", "MSFT"], "fiscal_year": {"gte": "2024", "lte": "2024"}},
    )

    assert [result["chunk_id"] for result in results] == [chunks()[0]["chunk_id"]]


def test_json_snapshot_roundtrip_and_manifest_validation(tmp_path):
    index = BM25Index()
    index.build(chunks())
    path = tmp_path / "bm25.json"
    manifest = index.save(str(path), collection_name="test-filings")

    loaded = BM25Index()
    loaded.load(str(path))

    assert loaded.id_fingerprint == manifest["id_fingerprint"]
    assert loaded.validate_ids([chunk["chunk_id"] for chunk in chunks()])["aligned"] is True
    assert loaded.search("net sales")
    assert json.loads(path.read_text())["manifest"]["collection_name"] == "test-filings"


def test_build_rejects_duplicate_ids():
    index = BM25Index()
    with pytest.raises(ValueError, match="duplicate"):
        index.build(chunks() + [chunks()[0]])


def test_empty_corpus_is_valid_and_search_returns_empty():
    index = BM25Index()
    index.build([])

    assert index.search("anything") == []
    assert index.id_fingerprint


def test_legacy_pickle_is_rejected_by_default(tmp_path):
    path = tmp_path / "old.pkl"
    path.write_bytes(b"not trusted")
    with pytest.raises(ValueError, match="legacy pickle"):
        BM25Index().load(str(path))


def test_concurrent_snapshot_writes_never_expose_partial_json(tmp_path):
    path = tmp_path / "shared.json"
    snapshots = []
    for count in range(1, 7):
        index = BM25Index()
        index.build(chunks()[:count % len(chunks()) + 1], collection_name=f"snapshot-{count}")
        snapshots.append(index)

    with ThreadPoolExecutor(max_workers=len(snapshots)) as pool:
        list(pool.map(lambda index: index.save(str(path)), snapshots))

    parsed = json.loads(path.read_text())
    assert parsed["manifest"]["chunk_count"] == len(parsed["documents"])
    loaded = BM25Index()
    loaded.load(str(path))
    assert len(loaded.chunk_ids) == parsed["manifest"]["chunk_count"]
