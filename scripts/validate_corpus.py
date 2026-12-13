"""Validate dense/sparse ID alignment and required payload coverage."""

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from qdrant_client import QdrantClient

from finsight.indexing.bm25_index import BM25Index

CORE_FIELDS = ("text", "ticker", "doc_type", "filing_date", "section", "chunk_type")


def inspect_collection(url: str, collection: str) -> tuple[list[str], dict]:
    client = QdrantClient(url=url)
    ids = []
    counts = {field: 0 for field in CORE_FIELDS}
    missing_by_field = {field: 0 for field in CORE_FIELDS}
    section_unknown = 0
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection,
            limit=512,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        for point in points:
            ids.append(str(point.id))
            payload = point.payload or {}
            for field in CORE_FIELDS:
                if payload.get(field) is None or payload.get(field) == "":
                    missing_by_field[field] += 1
                else:
                    counts[field] += 1
            if payload.get("section") in (None, "", "unknown"):
                section_unknown += 1
        if offset is None:
            break
    return ids, {
        "count": len(ids),
        "unique_count": len(set(ids)),
        "field_coverage": counts,
        "missing_by_field": missing_by_field,
        "section_unknown_count": section_unknown,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--collection", default=os.getenv("QDRANT_COLLECTION", "finsight_filings"))
    parser.add_argument("--url", default=os.getenv("QDRANT_URL", "http://localhost:6333"))
    parser.add_argument("--bm25", default="data/processed/bm25_index.json")
    parser.add_argument("--strict-fiscal-period", action="store_true")
    args = parser.parse_args()

    index = BM25Index()
    index.load(args.bm25)
    dense_ids, report = inspect_collection(args.url, args.collection)
    alignment = index.validate_ids(dense_ids)
    report["collection"] = args.collection
    report["snapshot_id"] = index.manifest.get("snapshot_id")
    report["bm25_manifest_collection"] = index.manifest.get("collection_name")
    report["alignment"] = alignment
    report["fiscal_period_coverage"] = {
        key: sum(bool(meta.get(key)) for meta in index.chunk_metadata)
        for key in ("cik", "fiscal_year", "fiscal_period", "accession_number")
    }

    manifest_matches = report["bm25_manifest_collection"] == args.collection
    report["manifest_matches_collection"] = manifest_matches
    print(json.dumps(report, indent=2, sort_keys=True))
    failed = (
        report["count"] != report["unique_count"]
        or not alignment["aligned"]
        or not manifest_matches
        or any(report["missing_by_field"].values())
    )
    if (
        args.strict_fiscal_period
        and report["fiscal_period_coverage"]["fiscal_year"] != report["count"]
    ):
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
