"""Build a JSON BM25 snapshot that matches a named Qdrant collection."""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from finsight.indexing.bm25_index import build_bm25_from_qdrant


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--collection", default=os.getenv("QDRANT_COLLECTION", "finsight_filings"))
    parser.add_argument("--url", default=os.getenv("QDRANT_URL", "http://localhost:6333"))
    parser.add_argument("--output", default="data/processed/bm25_index.json")
    args = parser.parse_args()
    index = build_bm25_from_qdrant(args.url, args.collection, args.output)
    print(
        f"Built {len(index.chunk_ids)} BM25 records for {args.collection}; "
        f"snapshot={index.manifest['snapshot_id']} output={args.output}"
    )


if __name__ == "__main__":
    main()
