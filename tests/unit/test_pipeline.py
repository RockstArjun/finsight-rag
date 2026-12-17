import time
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import get_context
from threading import Lock

import pytest

from finsight.ingestion import pipeline


def _process_lock_worker(barrier, events, worker_id):
    barrier.wait(timeout=5)
    with pipeline._source_ingestion_lock("cross-process-fixture.html"):
        entered = time.monotonic()
        events.put(("enter", worker_id, entered))
        time.sleep(0.15)
        events.put(("exit", worker_id, time.monotonic()))


class FakeStore:
    def __init__(self, *, upsert_error=None):
        self.existing = ["old-id", "stable-id"]
        self.upsert_error = upsert_error
        self.deleted = []
        self.upserted = []

    def count_by_source_file(self, source_file):
        return len(self.existing)

    def ids_by_source_file(self, source_file):
        return list(self.existing)

    def upsert(self, chunks):
        if self.upsert_error:
            raise self.upsert_error
        self.upserted.extend(chunks)
        return len(chunks)

    def delete_ids(self, chunk_ids):
        self.deleted.extend(chunk_ids)
        self.existing = [chunk_id for chunk_id in self.existing if chunk_id not in chunk_ids]
        return len(chunk_ids)


def stub_pipeline(monkeypatch, *, loader_error=None, chunks=None):
    class Loader:
        def load(self, path):
            if loader_error:
                raise loader_error
            return [object()]

    class Prose:
        def split(self, docs):
            return (
                chunks
                if chunks is not None
                else [{"chunk_id": "stable-id", "text": "replacement", "metadata": {}}]
            )

    class Table:
        def split(self, docs):
            return []

    monkeypatch.setattr(pipeline, "SECFilingLoader", Loader)
    monkeypatch.setattr(pipeline, "ProseChunker", Prose)
    monkeypatch.setattr(pipeline, "TableChunker", Table)


def test_ingestion_upserts_replacement_before_deleting_only_stale_ids(tmp_path, monkeypatch):
    stub_pipeline(monkeypatch)
    store = FakeStore()

    result = pipeline.ingest_file(str(tmp_path / "AAPL_10-K_2024-11-01.html"), store)

    assert result["vectors_upserted"] == 1
    assert result["stale_vectors_deleted"] == 1
    assert store.deleted == ["old-id"]
    assert store.existing == ["stable-id"]


def test_parse_failure_keeps_previous_source_untouched(tmp_path, monkeypatch):
    stub_pipeline(monkeypatch, loader_error=RuntimeError("parse failed"))
    store = FakeStore()

    with pytest.raises(RuntimeError, match="parse failed"):
        pipeline.ingest_file(str(tmp_path / "AAPL_10-K_2024-11-01.html"), store)

    assert store.deleted == []
    assert store.existing == ["old-id", "stable-id"]


def test_upsert_failure_keeps_previous_source_untouched(tmp_path, monkeypatch):
    stub_pipeline(monkeypatch)
    store = FakeStore(upsert_error=RuntimeError("embedding failed"))

    with pytest.raises(RuntimeError, match="embedding failed"):
        pipeline.ingest_file(str(tmp_path / "AAPL_10-K_2024-11-01.html"), store)

    assert store.deleted == []
    assert store.existing == ["old-id", "stable-id"]


def test_empty_replacement_does_not_remove_old_source(tmp_path, monkeypatch):
    stub_pipeline(monkeypatch, chunks=[])
    store = FakeStore()

    with pytest.raises(ValueError, match="previous indexed source was retained"):
        pipeline.ingest_file(str(tmp_path / "AAPL_10-K_2024-11-01.html"), store)

    assert store.deleted == []
    assert store.existing == ["old-id", "stable-id"]


def test_concurrent_refreshes_of_same_source_are_serialized(tmp_path, monkeypatch):
    stub_pipeline(monkeypatch)

    class SlowStore(FakeStore):
        def __init__(self):
            super().__init__()
            self.calls = []
            self.guard = Lock()

        def count_by_source_file(self, source_file):
            time.sleep(0.02)
            return super().count_by_source_file(source_file)

        def upsert(self, chunks):
            with self.guard:
                self.calls.append("upsert")
            time.sleep(0.02)
            return super().upsert(chunks)

        def delete_ids(self, chunk_ids):
            with self.guard:
                self.calls.append(("delete", tuple(chunk_ids)))
            return super().delete_ids(chunk_ids)

    store = SlowStore()
    path = str(tmp_path / "AAPL_10-K_2024-11-01.html")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: pipeline.ingest_file(path, store), range(2)))

    assert all(result["vectors_upserted"] == 1 for result in results)
    assert store.calls == ["upsert", ("delete", ("old-id",)), "upsert"]


def test_source_lock_serializes_independent_processes():
    context = get_context("spawn")
    barrier = context.Barrier(2)
    events = context.Queue()
    processes = [
        context.Process(target=_process_lock_worker, args=(barrier, events, worker_id))
        for worker_id in range(2)
    ]
    for process in processes:
        process.start()
    # Spawned workers import the full application and can take several seconds
    # under coverage or a busy CI runner before reaching the barrier.
    observed = [events.get(timeout=60) for _ in range(4)]
    for process in processes:
        process.join(timeout=60)
        assert process.exitcode == 0

    enters = sorted((event for event in observed if event[0] == "enter"), key=lambda e: e[2])
    exits = {event[1]: event[2] for event in observed if event[0] == "exit"}
    assert len(enters) == 2
    assert enters[1][2] >= exits[enters[0][1]]
