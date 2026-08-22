"""
Translate query-analysis output (e.g. {"ticker": "AAPL", "fiscal_year": [2023, 2024],
"doc_type": "10-K"}) into the Qdrant payload filter and BM25 pre-filter format.
Kept separate so retrieval and indexing don't need to know about LangGraph
state shape.
"""


def build_filters(parsed_entities: dict) -> dict:
    raise NotImplementedError
