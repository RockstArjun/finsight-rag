"""
Sparse keyword index (BM25) built over the same chunks as the vector store.
Critical for financial RAG because exact terms matter — ticker symbols,
GAAP line-item names, dollar figures — and dense embeddings alone often miss
exact-match lexical signals that BM25 catches reliably.
"""


class BM25Index:
    def build(self, chunks: list[dict]) -> None:
        raise NotImplementedError

    def search(self, query: str, k: int) -> list[dict]:
        raise NotImplementedError
