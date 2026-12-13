import pytest

from finsight.indexing import vectorstore
from finsight.indexing.vectorstore import VectorStore


def make_chunks(count):
    return [
        {
            "chunk_id": f"chunk-{index}",
            "text": f"Financial filing evidence {index}",
            "chunk_type": "prose",
            "token_count": 4,
            "chunk_index": index,
            "metadata": {"ticker": "AAPL"},
        }
        for index in range(count)
    ]


class FakeEmbedder:
    def __init__(self, fail_on_call=None):
        self.calls = []
        self.fail_on_call = fail_on_call

    def embed_documents(self, texts):
        self.calls.append(list(texts))
        if self.fail_on_call == len(self.calls):
            raise RuntimeError("embedding failed")
        return [[float(len(texts)), 1.0] for _ in texts]


class FakeClient:
    def __init__(self):
        self.upsert_batches = []

    def upsert(self, *, collection_name, points):
        self.upsert_batches.append((collection_name, points))


def make_store(embedder):
    store = VectorStore.__new__(VectorStore)
    store.collection = "unit-test"
    store.embedder = embedder
    store.client = FakeClient()
    return store


def test_upsert_batches_embedding_and_qdrant_writes():
    embedder = FakeEmbedder()
    store = make_store(embedder)
    chunks = make_chunks(260)

    count = store.upsert(chunks)

    assert count == len(chunks)
    assert all(len(batch) <= vectorstore.EMBEDDING_BATCH_SIZE for batch in embedder.calls)
    assert all(
        len(batch) * 4 <= vectorstore.EMBEDDING_BATCH_TOKEN_BUDGET for batch in embedder.calls
    )
    assert [len(batch) for _, batch in store.client.upsert_batches] == [128, 128, 4]
    assert all(name == "unit-test" for name, _ in store.client.upsert_batches)


def test_embedding_failure_does_not_write_partial_replacement():
    embedder = FakeEmbedder(fail_on_call=2)
    store = make_store(embedder)

    with pytest.raises(RuntimeError, match="embedding failed"):
        store.upsert(make_chunks(vectorstore.EMBEDDING_BATCH_SIZE + 1))

    assert store.client.upsert_batches == []


def test_embedding_batch_size_tracks_chunk_token_counts():
    embedder = FakeEmbedder()
    store = make_store(embedder)
    chunks = make_chunks(9)
    for chunk in chunks:
        chunk["token_count"] = 2_000

    store.upsert(chunks)

    assert [len(batch) for batch in embedder.calls] == [4, 4, 1]
