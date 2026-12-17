"""Sparse BM25 index with a safe JSON snapshot and corpus identity manifest."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from threading import RLock

from rank_bm25 import BM25Okapi

from finsight.retrieval.filters import metadata_matches, visibility_matches

_FORMAT_VERSION = 1


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _fingerprint(ids: list[str]) -> str:
    digest = hashlib.sha256()
    for chunk_id in sorted(ids):
        digest.update(chunk_id.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


class BM25Index:
    def __init__(self):
        self._lock = RLock()
        self.bm25: BM25Okapi | None = None
        self.chunk_ids: list[str] = []
        self.chunk_texts: list[str] = []
        self.chunk_metadata: list[dict] = []
        self.manifest: dict = {}

    @property
    def id_fingerprint(self) -> str:
        return _fingerprint(self.chunk_ids)

    def build(self, chunks: list[dict], collection_name: str | None = None) -> None:
        with self._lock:
            ids = [str(chunk["chunk_id"]) for chunk in chunks]
            if len(ids) != len(set(ids)):
                raise ValueError("BM25 corpus contains duplicate chunk IDs")
            if any(not chunk.get("text") for chunk in chunks):
                raise ValueError("BM25 chunks must contain non-empty text")

            self.chunk_ids = ids
            self.chunk_texts = [str(chunk["text"]) for chunk in chunks]
            self.chunk_metadata = [dict(chunk.get("metadata") or {}) for chunk in chunks]
            self._rebuild_bm25(collection_name=collection_name)

    def _rebuild_bm25(self, collection_name: str | None = None) -> None:
        resolved_collection = collection_name if collection_name is not None else self.manifest.get("collection_name")
        tokenized = [tokenize(text) for text in self.chunk_texts]
        self.bm25 = BM25Okapi(tokenized) if tokenized else None
        self.manifest = {
            "format_version": _FORMAT_VERSION,
            "created_at": datetime.now(UTC).isoformat(),
            "collection_name": resolved_collection,
            "chunk_count": len(self.chunk_ids),
            "unique_id_count": len(set(self.chunk_ids)),
            "id_fingerprint": self.id_fingerprint,
            "snapshot_id": (
                f"{resolved_collection}:{self.id_fingerprint[:16]}"
                if resolved_collection
                else None
            ),
        }

    def add_documents(self, chunks: list[dict]) -> int:
        if not chunks:
            return 0
        with self._lock:
            existing_ids = set(self.chunk_ids)
            added = 0
            for chunk in chunks:
                cid = str(chunk["chunk_id"])
                text = str(chunk.get("text") or "")
                if cid in existing_ids or not text:
                    continue
                existing_ids.add(cid)
                self.chunk_ids.append(cid)
                self.chunk_texts.append(text)
                self.chunk_metadata.append(dict(chunk.get("metadata") or {}))
                added += 1
            if added:
                self._rebuild_bm25()
            return added

    def remove_by_document_id(self, org_id: str, document_id: str) -> int:
        with self._lock:
            kept_ids: list[str] = []
            kept_texts: list[str] = []
            kept_meta: list[dict] = []
            removed = 0
            for cid, text, meta in zip(self.chunk_ids, self.chunk_texts, self.chunk_metadata):
                if str(meta.get("tenant_id") or "") == str(org_id) and str(
                    meta.get("document_id") or ""
                ) == str(document_id):
                    removed += 1
                    continue
                kept_ids.append(cid)
                kept_texts.append(text)
                kept_meta.append(meta)
            if removed:
                self.chunk_ids = kept_ids
                self.chunk_texts = kept_texts
                self.chunk_metadata = kept_meta
                self._rebuild_bm25()
            return removed

    def search(
        self,
        query: str,
        k: int = 12,
        filters: dict | None = None,
        *,
        tenant_id: str | None = None,
    ) -> list[dict]:
        with self._lock:
            if k <= 0 or not query.strip() or not self.chunk_ids or self.bm25 is None:
                return []
            scores = self.bm25.get_scores(tokenize(query))
            eligible = [
                i
                for i, metadata in enumerate(self.chunk_metadata)
                if metadata_matches(metadata, filters or {})
                and visibility_matches(metadata, tenant_id)
            ]
            ranked = sorted(eligible, key=lambda i: (-float(scores[i]), self.chunk_ids[i]))
            return [
                {
                    "chunk_id": self.chunk_ids[i],
                    "text": self.chunk_texts[i],
                    "score": float(scores[i]),
                    "metadata": dict(self.chunk_metadata[i]),
                }
                for i in ranked[:k]
                if scores[i] > 0
            ]

    def save(self, path: str, collection_name: str | None = None) -> dict:
        if collection_name is not None:
            self.manifest["collection_name"] = collection_name
        self.manifest.update(
            {
                "format_version": _FORMAT_VERSION,
                "chunk_count": len(self.chunk_ids),
                "unique_id_count": len(set(self.chunk_ids)),
                "id_fingerprint": self.id_fingerprint,
            }
        )
        snapshot = {
            "manifest": self.manifest,
            "documents": [
                {"chunk_id": chunk_id, "text": text, "metadata": metadata}
                for chunk_id, text, metadata in zip(
                    self.chunk_ids, self.chunk_texts, self.chunk_metadata
                )
            ],
        }
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Readers must see either the previous complete snapshot or this one;
        # never a partially written JSON file during a concurrent refresh.
        fd, temporary_name = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as temporary:
                json.dump(snapshot, temporary, ensure_ascii=False, separators=(",", ":"))
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temporary_name, target)
        except BaseException:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise
        return dict(self.manifest)

    def load(self, path: str) -> None:
        target = Path(path)
        if target.suffix.lower() in {".pkl", ".pickle"}:
            raise ValueError(
                "legacy pickle loading is disabled; rebuild the trusted corpus as a JSON snapshot"
            )
        data = json.loads(target.read_text())
        manifest = data.get("manifest", {})
        if manifest.get("format_version") != _FORMAT_VERSION:
            raise ValueError("unsupported BM25 snapshot format version")
        documents = data.get("documents")
        if not isinstance(documents, list):
            raise TypeError("BM25 snapshot documents must be a list")
        self.build(documents, collection_name=manifest.get("collection_name"))
        expected = manifest.get("id_fingerprint")
        if expected and expected != self.id_fingerprint:
            raise ValueError("BM25 snapshot ID fingerprint does not match document records")
        if manifest.get("chunk_count") != len(self.chunk_ids):
            raise ValueError("BM25 snapshot chunk count does not match document records")
        self.manifest = manifest

    def validate_ids(self, dense_ids: list[str]) -> dict:
        dense_set = set(map(str, dense_ids))
        sparse_set = set(self.chunk_ids)
        return {
            "aligned": dense_set == sparse_set and len(dense_ids) == len(dense_set),
            "dense_count": len(dense_ids),
            "sparse_count": len(self.chunk_ids),
            "dense_unique_count": len(dense_set),
            "sparse_unique_count": len(sparse_set),
            "dense_only_count": len(dense_set - sparse_set),
            "sparse_only_count": len(sparse_set - dense_set),
            "dense_id_fingerprint": _fingerprint(list(dense_set)),
            "sparse_id_fingerprint": self.id_fingerprint,
        }


def build_bm25_from_qdrant(
    qdrant_url: str,
    collection: str,
    save_path: str = "data/processed/bm25_index.json",
) -> BM25Index:
    from qdrant_client import QdrantClient

    client = QdrantClient(url=qdrant_url)
    chunks = []
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection,
            limit=250,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        for point in points:
            payload = dict(point.payload or {})
            text = payload.pop("text", None)
            if text:
                chunks.append({"chunk_id": str(point.id), "text": text, "metadata": payload})
        if offset is None:
            break

    index = BM25Index()
    index.build(chunks, collection_name=collection)
    index.save(save_path, collection_name=collection)
    return index
