import sys, os
sys.path.insert(0, "src")
from finsight.indexing.bm25_index import build_bm25_from_qdrant

build_bm25_from_qdrant(
    qdrant_url=os.getenv("QDRANT_URL", "http://localhost:6333"),
    collection=os.getenv("QDRANT_COLLECTION", "finsight_filings"),
)
