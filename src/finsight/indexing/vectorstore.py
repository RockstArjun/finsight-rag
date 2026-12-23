"""
Qdrant client wrapper: collection creation (with payload indexes on ticker,
fiscal_year, doc_type, section for fast metadata filtering), upsert, and
similarity search. Keep this the ONLY place that talks to Qdrant directly so
retrieval code stays storage-agnostic.
"""

from datetime import date

from qdrant_client import QdrantClient
from qdrant_client.models import (
    DatetimeRange,
    Distance,
    FieldCondition,
    Filter,
    IsEmptyCondition,
    MatchAny,
    MatchValue,
    PayloadField,
    PointIdsList,
    PointStruct,
    Range,
    VectorParams,
)

from finsight.retrieval.filters import section_matches, strip_reserved_filters, visibility_matches

EMBEDDING_BATCH_SIZE = 32
EMBEDDING_BATCH_TOKEN_BUDGET = 8_000
QDRANT_UPSERT_BATCH_SIZE = 128


class VectorStore:
    def __init__(self, url: str, collection: str, embedder, vector_dim: int = 1024):
        self.client = QdrantClient(url=url)
        self.collection = collection
        self.embedder = embedder
        self.vector_dim = vector_dim
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        existing = [c.name for c in self.client.get_collections().collections]
        if self.collection not in existing:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=self.vector_dim, distance=Distance.COSINE),
            )

    def upsert(self, chunks: list[dict]) -> int:
        """
        chunks: list of dicts with keys "chunk_id", "text", "chunk_type",
        "token_count", "chunk_index", "metadata" (as produced by the chunkers).
        Embeds each chunk's text and upserts it into Qdrant.
        Returns the number of points upserted.
        """
        if not chunks:
            return 0
        texts = [c["text"] for c in chunks]
        # Ollama's tokenizer and embedding endpoints can reject very large
        # filings when submitted as a single request. Stage every vector in
        # bounded batches before writing anything to Qdrant.
        vectors = []
        offset = 0
        while offset < len(texts):
            batch_end = offset
            estimated_tokens = 0
            while batch_end < len(texts) and batch_end - offset < EMBEDDING_BATCH_SIZE:
                chunk_tokens = max(1, int(chunks[batch_end].get("token_count") or 500))
                if (
                    batch_end > offset
                    and estimated_tokens + chunk_tokens > EMBEDDING_BATCH_TOKEN_BUDGET
                ):
                    break
                estimated_tokens += chunk_tokens
                batch_end += 1
            vectors.extend(self.embedder.embed_documents(texts[offset:batch_end]))
            offset = batch_end
        if len(vectors) != len(chunks):
            raise RuntimeError(
                f"Expected {len(chunks)} embeddings, received {len(vectors)}; no points were written"
            )

        points = []
        for chunk, vector in zip(chunks, vectors):
            payload = {
                **chunk.get("metadata", {}),
                "text": chunk["text"],
                "chunk_type": chunk["chunk_type"],
                "token_count": chunk["token_count"],
                "chunk_index": chunk.get("chunk_index"),
            }
            points.append(
                PointStruct(
                    id=chunk["chunk_id"],
                    vector=vector,
                    payload=payload,
                )
            )

        for offset in range(0, len(points), QDRANT_UPSERT_BATCH_SIZE):
            self.client.upsert(
                collection_name=self.collection,
                points=points[offset : offset + QDRANT_UPSERT_BATCH_SIZE],
            )
        return len(points)

    def similarity_search(
        self,
        query: str,
        k: int,
        filters: dict | None = None,
        *,
        tenant_id: str | None = None,
    ) -> list[dict]:
        query_vector = self.embedder.embed_query(query)
        qdrant_filter = self._build_tenant_filter(filters or {}, tenant_id=tenant_id)

        results = self.client.query_points(
            collection_name=self.collection,
            query=query_vector,
            limit=k,
            query_filter=qdrant_filter,
        ).points

        hits = [
            {
                "chunk_id": str(point.id),
                "text": (point.payload or {}).get("text", ""),
                "score": point.score,
                "metadata": {key: val for key, val in (point.payload or {}).items() if key != "text"},
            }
            for point in results
            if visibility_matches(point.payload or {}, tenant_id)
        ]

        # Canonical SEC section fallback when curly quotes or truncated Item titles miss Qdrant MatchValue.
        if not hits and filters and "section" in filters:
            relaxed = {key: val for key, val in filters.items() if key != "section"}
            fallback_filter = self._build_tenant_filter(relaxed, tenant_id=tenant_id)
            broad_points = self.client.query_points(
                collection_name=self.collection,
                query=query_vector,
                limit=max(k * 6, 48),
                query_filter=fallback_filter,
            ).points
            hits = [
                {
                    "chunk_id": str(point.id),
                    "text": (point.payload or {}).get("text", ""),
                    "score": point.score,
                    "metadata": {
                        key: val for key, val in (point.payload or {}).items() if key != "text"
                    },
                }
                for point in broad_points
                if visibility_matches(point.payload or {}, tenant_id)
                and section_matches((point.payload or {}).get("section"), filters["section"])
            ][:k]

        return hits

    def upsert_private_chunks(self, chunks: list[dict]) -> int:
        return self.upsert(chunks)

    def delete_by_document_id(self, org_id: str, document_id: str) -> int:
        selector = self._build_filter({"tenant_id": org_id, "document_id": document_id})
        existing = self.client.count(collection_name=self.collection, count_filter=selector).count
        if existing == 0:
            return 0
        self.client.delete(collection_name=self.collection, points_selector=selector)
        return existing

    def count_by_source_file(self, source_file: str) -> int:
        """How many points already exist for this exact source file."""
        result = self.client.count(
            collection_name=self.collection,
            count_filter=self._build_filter({"source_file": source_file}),
        )
        return result.count

    def delete_by_source_file(self, source_file: str) -> int:
        """Delete all points belonging to a given source file. Returns count deleted."""
        existing = self.count_by_source_file(source_file)
        if existing == 0:
            return 0

        self.client.delete(
            collection_name=self.collection,
            points_selector=self._build_filter({"source_file": source_file}),
        )
        return existing

    def ids_by_source_file(self, source_file: str) -> list[str]:
        ids = []
        offset = None
        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection,
                scroll_filter=self._build_filter({"source_file": source_file}),
                limit=512,
                offset=offset,
                with_payload=False,
                with_vectors=False,
            )
            ids.extend(str(point.id) for point in points)
            if offset is None:
                return ids

    def delete_ids(self, chunk_ids: list[str]) -> int:
        if not chunk_ids:
            return 0
        self.client.delete(
            collection_name=self.collection,
            points_selector=PointIdsList(points=chunk_ids),
        )
        return len(chunk_ids)

    def all_ids(self) -> list[str]:
        ids = []
        offset = None
        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection,
                limit=512,
                offset=offset,
                with_payload=False,
                with_vectors=False,
            )
            ids.extend(str(point.id) for point in points)
            if offset is None:
                return ids

    def expand_parent_context(
        self,
        results: list[dict],
        window: int = 1,
        *,
        tenant_id: str | None = None,
    ) -> list[dict]:
        """Attach neighboring child chunks from the same logical section parent."""
        if window < 1 or not results:
            return results
        parent_cache: dict[str, list[dict]] = {}
        expanded = []
        for result in results:
            item = dict(result)
            metadata = item.get("metadata", {})
            parent_id = metadata.get("parent_id")
            if not parent_id or metadata.get("chunk_index") is None:
                item["context_chunks"] = []
                expanded.append(item)
                continue
            if parent_id not in parent_cache:
                points, _ = self.client.scroll(
                    collection_name=self.collection,
                    scroll_filter=self._build_tenant_filter({"parent_id": parent_id}, tenant_id=tenant_id),
                    limit=256,
                    with_payload=True,
                    with_vectors=False,
                )
                parent_cache[parent_id] = sorted(
                    [
                        {
                            "chunk_id": str(point.id),
                            "text": (point.payload or {}).get("text", ""),
                            "metadata": {
                                key: value
                                for key, value in (point.payload or {}).items()
                                if key != "text"
                            },
                        }
                        for point in points
                        if visibility_matches(point.payload or {}, tenant_id)
                    ],
                    key=lambda child: child["metadata"].get("chunk_index", -1),
                )
            siblings = parent_cache[parent_id]
            index = next(
                (i for i, child in enumerate(siblings) if child["chunk_id"] == item["chunk_id"]),
                None,
            )
            if index is None:
                item["context_chunks"] = []
            else:
                start, end = max(0, index - window), min(len(siblings), index + window + 1)
                item["context_chunks"] = [
                    child for i, child in enumerate(siblings[start:end], start=start) if i != index
                ]
            expanded.append(item)
        return expanded

    def count(self) -> int:
        return self.client.count(collection_name=self.collection).count

    @classmethod
    def _build_tenant_filter(cls, filters: dict, *, tenant_id: str | None = None) -> Filter:
        cleaned = strip_reserved_filters(filters)
        conditions = list(cls._build_filter(cleaned).must or [])
        public_condition = IsEmptyCondition(is_empty=PayloadField(key="tenant_id"))
        if tenant_id:
            private_condition = Filter(
                must=[
                    FieldCondition(key="tenant_id", match=MatchValue(value=str(tenant_id))),
                    FieldCondition(key="visibility", match=MatchValue(value="private")),
                ]
            )
            conditions.append(Filter(should=[public_condition, private_condition]))
        else:
            conditions.append(public_condition)
        return Filter(must=conditions)

    @staticmethod
    def _build_filter(filters: dict) -> Filter:
        conditions = []
        for key, value in filters.items():
            if isinstance(value, dict):
                if key == "filing_date":
                    range_values = {
                        bound: date.fromisoformat(str(raw)) for bound, raw in value.items()
                    }
                    conditions.append(FieldCondition(key=key, range=DatetimeRange(**range_values)))
                else:
                    conditions.append(FieldCondition(key=key, range=Range(**value)))
            elif isinstance(value, (list, tuple, set)):
                conditions.append(FieldCondition(key=key, match=MatchAny(any=list(value))))
            else:
                conditions.append(FieldCondition(key=key, match=MatchValue(value=value)))
        return Filter(must=conditions)
