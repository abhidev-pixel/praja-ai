
import re
import json
from pathlib import Path

# Project folders
PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = PROJECT_DIR / "extracted_text" / "Kerala_Police_Act_2011.txt"
OUTPUT_DIR = PROJECT_DIR / "chunks"

OUTPUT_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "kerala_police_act_chunks.jsonl"

ACT_NAME = "Kerala Police Act, 2011"
ACT_NUMBER = "Act 8 of 2011"

# Match legal section headings, e.g.
# 1. Short title, extent and commencement
# 2. Definitions
SECTION_PATTERN = re.compile(
    r"(?m)^\s*(\d{1,3})\.\s+(?=[A-Z])"
)

def get_pdf_page(text, position):
    """Find the extracted PDF page containing this text position."""
    markers = list(re.finditer(r"(?m)^--- Page (\d+) ---\s*$", text[:position]))

    if markers:
        return int(markers[-1].group(1))

    return None


def extract_sections(text):
    matches = list(SECTION_PATTERN.finditer(text))

    chunks = []

    for index, match in enumerate(matches):
        start = match.start()

        if index + 1 < len(matches):
            end = matches[index + 1].start()
        else:
            end = len(text)

        section_text = text[start:end].strip()

        # Collapse whitespace for easier metadata extraction.
        normalized = re.sub(r"\s+", " ", section_text)

        section_number = int(match.group(1))

        chapter_match = re.search(
            r"\(CHAPTER\s+([IVX]+);\s*Gazette\s+p\.\s*(\d+)\)",
            normalized,
            re.IGNORECASE
        )

        chapter = chapter_match.group(1) if chapter_match else None
        gazette_page = int(chapter_match.group(2)) if chapter_match else None

        # Extract the heading without chapter/page metadata.
        heading = normalized.split("(", 1)[0].strip()

        pdf_start_page = get_pdf_page(text, start)
        pdf_end_page = get_pdf_page(text, end - 1)

        chunk = {
            "act_name": ACT_NAME,
            "act_number": ACT_NUMBER,
            "section_number": section_number,
            "section_title": heading,
            "chapter": chapter,
            "gazette_start_page": gazette_page,
            "pdf_start_page": pdf_start_page,
            "pdf_end_page": pdf_end_page,
            "source_file": INPUT_FILE.name,
            "translation_status": "unofficial_working_transcription",
            "verification_status": "requires_legal_verification",
            "text": section_text
        }

        chunks.append(chunk)

    return chunks


def main():
    if not INPUT_FILE.exists():
        print(f"Input file not found: {INPUT_FILE}")
        return

    text = INPUT_FILE.read_text(encoding="utf-8")

    chunks = extract_sections(text)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print("\nLegal chunking completed!")
    print(f"Total sections detected: {len(chunks)}")
    print(f"Output file: {OUTPUT_FILE}")

    print("\nFirst 5 sections:")
    for chunk in chunks[:5]:
        print(
            f"Section {chunk['section_number']}: "
            f"{chunk['section_title']}"
        )


if __name__ == "__main__":
    main()
