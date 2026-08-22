"""
Qdrant client wrapper: collection creation (with payload indexes on ticker,
fiscal_year, doc_type, section for fast metadata filtering), upsert, and
similarity search. Keep this the ONLY place that talks to Qdrant directly so
retrieval code stays storage-agnostic.
"""

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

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
        vectors = self.embedder.embed_documents(texts)

        points = []
        for chunk, vector in zip(chunks, vectors):
            payload = {
                "text": chunk["text"],
                "chunk_type": chunk["chunk_type"],
                "token_count": chunk["token_count"],
                **chunk["metadata"],
            }
            points.append(
                PointStruct(
                    id=chunk["chunk_id"],
                    vector=vector,
                    payload=payload,
                )
            )

        self.client.upsert(collection_name=self.collection, points=points)
        return len(points)

    def similarity_search(self, query: str, k: int, filters: dict | None = None) -> list[dict]:
        query_vector = self.embedder.embed_query(query)
        qdrant_filter = self._build_filter(filters) if filters else None

        results = self.client.query_points(
            collection_name=self.collection,
            query=query_vector,
            limit=k,
            query_filter=qdrant_filter,
        ).points

        return [
            {
                "chunk_id": str(point.id),
                "text": point.payload.get("text", ""),
                "score": point.score,
                "metadata": {k: v for k, v in point.payload.items() if k != "text"},
            }
            for point in results
        ]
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

    def count(self) -> int:
        return self.client.count(collection_name=self.collection).count

    @staticmethod
    def _build_filter(filters: dict) -> Filter:
        conditions = [
            FieldCondition(key=key, match=MatchValue(value=value))
            for key, value in filters.items()
        ]
        return Filter(must=conditions)
    
