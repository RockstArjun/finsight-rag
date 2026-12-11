"""
Sparse keyword index (BM25) built over the same chunks as the vector store.
Critical for financial RAG because exact terms matter — ticker symbols,
GAAP line-item names, dollar figures — and dense embeddings alone often miss
exact-match lexical signals that BM25 catches reliably.
"""

import pickle
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

def tokenize(text: str) -> list[str]:
    text = text.lower()
    return re.findall(r"[a-z0-9]+", text)

class BM25Index:
    def __init__(self):
        self.bm25: BM25Okapi | None = None
        self.chunk_ids: list[str] = []
        self.chunk_texts: list[str] = []
        self.chunk_metadata: list[dict] = []

    def build(self, chunks: list[dict]) -> None:
        self.chunk_ids = [c["chunk_id"] for c in chunks]
        self.chunk_texts = [c["text"] for c in chunks]
        self.chunk_metadata = [c["metadata"] for c in chunks]

        tokenized_corpus = [tokenize(text) for text in self.chunk_texts]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def search(self, query: str, k: int = 12, filters: dict | None = None) -> list[dict]:
        if self.bm25 is None:
            raise RuntimeError("BM25Index not built yet — call .build() or .load() first")

        tokenized_query = tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)

        if filters:
            eligible_indices = [
                i for i, meta in enumerate(self.chunk_metadata)
                if all(meta.get(key) == value for key, value in filters.items())
            ]
        else:
            eligible_indices = list(range(len(self.chunk_ids)))

        ranked = sorted(eligible_indices, key=lambda i: scores[i], reverse=True)[:k]

        return [
            {
                "chunk_id": self.chunk_ids[i],
                "text": self.chunk_texts[i],
                "score": float(scores[i]),
                "metadata": self.chunk_metadata[i],
            }
            for i in ranked
            if scores[i] > 0
        ]

    def save(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(
                {
                    "chunk_ids": self.chunk_ids,
                    "chunk_texts": self.chunk_texts,
                    "chunk_metadata": self.chunk_metadata,
                    "bm25": self.bm25,
                },
                f,
            )

    def load(self, path: str) -> None:
        with open(path, "rb") as f:
            data = pickle.load(f)
        self.chunk_ids = data["chunk_ids"]
        self.chunk_texts = data["chunk_texts"]
        self.chunk_metadata = data["chunk_metadata"]
        self.bm25 = data["bm25"]

def build_bm25_from_qdrant(qdrant_url: str, collection: str, save_path: str = "data/processed/bm25_index.pkl") -> BM25Index:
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
        for p in points:
            payload = dict(p.payload)
            text = payload.pop("text")
            chunks.append({"chunk_id": str(p.id), "text": text, "metadata": payload})
        if offset is None:
            break

    index = BM25Index()
    index.build(chunks)
    index.save(save_path)
    print(f"Built BM25 index over {len(chunks)} chunks, saved to {save_path}")
    return index
