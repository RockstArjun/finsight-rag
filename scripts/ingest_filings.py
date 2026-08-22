"""
CLI: python scripts/ingest_filings.py --ticker AAPL --form 10-K
Pulls/loads filings from data/raw, runs the ingestion pipeline
(finsight.ingestion.pipeline.run_ingestion), and builds the indexes.

1. Picks up AAPL_10-K_2024-11-01.html from data/raw/

2. Reads it — extracts all text and tables
   (this is loaders.py)

3. Breaks it into small pieces called "chunks"
   e.g. "Apple's R&D expense was $31.4 billion in fiscal 2024..."
   (this is chunkers.py)

4. Converts each chunk into numbers (embeddings) using bge-m3
   e.g. [0.234, -0.891, 0.445, ...] 1024 numbers per chunk
   (this is indexing/embeddings.py)

5. Stores those numbers in Qdrant (your vector database)
   so later you can search "find me chunks similar to R&D expense"
   (this is indexing/vectorstore.py)
"""
"""
CLI: python scripts/ingest_filings.py --ticker AAPL --form 10-K
     python scripts/ingest_filings.py --all
Ingests matching filings from data/raw into Qdrant.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from finsight.ingestion.pipeline import run_ingestion


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", default=None, help="e.g. AAPL")
    parser.add_argument("--form", default=None, choices=["10-K", "10-Q", "8-K", None])
    parser.add_argument("--all", action="store_true", help="ingest every .html file in source-dir, ignoring --ticker/--form")
    parser.add_argument("--source-dir", default="data/raw")
    parser.add_argument("--no-replace", action="store_true", help="skip files already ingested instead of replacing them")
    args = parser.parse_args()

    if args.all and (args.ticker or args.form):
        print("⚠️  --all was passed alongside --ticker/--form — ignoring --ticker/--form, ingesting everything.")

    ticker = None if args.all else args.ticker
    form = None if args.all else args.form

    results = run_ingestion(
        source_dir=args.source_dir,
        ticker=ticker,
        form=form,
        force=not args.no_replace,
    )

    print(f"\n{'='*50}")
    print(f"Processed {len(results)} file(s)")

    total_vectors = sum(r.get("vectors_upserted", 0) for r in results)
    replaced = sum(1 for r in results if r.get("replaced"))
    skipped = sum(1 for r in results if r.get("skipped"))

    print(f"Total vectors upserted: {total_vectors}")
    if replaced:
        print(f"Files replaced (re-ingested): {replaced}")
    if skipped:
        print(f"Files skipped (already ingested): {skipped}")

    for r in results:
        if "error" in r:
            print(f"  ❌ {r['file']}: {r['error']}")
        elif r.get("skipped"):
            print(f"  ⏭️  {r['file']} — skipped, {r['existing_vectors']} vectors already exist")
        elif r.get("replaced"):
            print(f"  🔄 {r['file']} — replaced, {r['vectors_upserted']} vectors")
        else:
            print(f"  ✅ {r['file']} — {r['vectors_upserted']} vectors")


if __name__ == "__main__":
    main()