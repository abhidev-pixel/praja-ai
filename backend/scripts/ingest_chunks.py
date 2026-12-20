"""Reusable CLI script to ingest cleaned legal JSONL datasets into ChromaDB."""

import argparse
import sys
from pathlib import Path

# Allow running directly as `python scripts/ingest_chunks.py` from backend/
BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.rag.vector_store import get_vector_store  # noqa: E402


def main() -> None:
    default_jsonl = PROJECT_ROOT / "chunks" / "kerala_police_act_chunks_cleaned.jsonl"

    parser = argparse.ArgumentParser(
        description="Ingest cleaned legal JSONL chunks into Praja AI ChromaDB."
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=default_jsonl,
        help="Path to the cleaned JSONL file to ingest.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Update existing records with matching document IDs instead of skipping.",
    )
    args = parser.parse_args()

    store = get_vector_store()
    stats = store.ingest_jsonl(args.file, overwrite=args.overwrite)

    print("Ingestion complete:")
    print(f"  File:             {args.file}")
    print(f"  Total records:    {stats['total_records']}")
    print(f"  Inserted/Updated: {stats['inserted']}")
    print(f"  Skipped:          {stats['skipped']}")
    print(f"  Collection total: {stats['collection_total']}")


if __name__ == "__main__":
    main()
