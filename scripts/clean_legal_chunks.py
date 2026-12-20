
import json
import re
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_DIR / "chunks" / "kerala_police_act_chunks.jsonl"
OUTPUT_FILE = PROJECT_DIR / "chunks" / "kerala_police_act_chunks_cleaned.jsonl"


def clean_chunk_text(text):
    cleaned_lines = []

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue

        # Remove extracted PDF page separators
        if re.match(r"--- Page \d+ ---", line):
            continue

        # Remove Gazette page markers
        if re.match(r"\[Gazette page \d+\]", line, re.IGNORECASE):
            continue

        # Remove repeated document headers
        if "Kerala Police Act, 2011 (Act 8 of 2011)" in line:
            continue

        # Remove standalone PDF page numbers
        if re.match(r"^Page \d+$", line, re.IGNORECASE):
            continue

        # Remove standalone chapter headings belonging to page layout
        if re.match(r"^CHAPTER\s+[IVX]+$", line, re.IGNORECASE):
            continue

        # Remove end-of-document marker
        if line.startswith("[END OF THE ACT"):
            continue

        cleaned_lines.append(line)

    cleaned_text = "\n".join(cleaned_lines)

    # Remove chapter/Gazette metadata from the section's first heading
    cleaned_text = re.sub(
        r"\s*\(CHAPTER\s+[IVX]+;\s*Gazette\s+p\.\s*\d+\)",
        "",
        cleaned_text,
        count=1,
        flags=re.IGNORECASE
    )

    return cleaned_text.strip()


def main():
    if not INPUT_FILE.exists():
        print("Original chunk file not found!")
        return

    chunks = []

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            chunks.append(json.loads(line))

    for chunk in chunks:
        chunk["text"] = clean_chunk_text(chunk["text"])

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

    print("\nCleaning completed!")
    print(f"Total chunks: {len(chunks)}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
