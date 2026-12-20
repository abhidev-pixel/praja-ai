
from pathlib import Path
import pymupdf

PROJECT_DIR = Path(__file__).resolve().parent.parent

PDF_DIR = PROJECT_DIR / "legal_documents"
OUTPUT_DIR = PROJECT_DIR / "extracted_text"

OUTPUT_DIR.mkdir(exist_ok=True)

pdf_files = list(PDF_DIR.rglob("*.pdf"))

if not pdf_files:
    print("No PDF files found!")
    raise SystemExit

for pdf_path in pdf_files:
    print(f"\nReading: {pdf_path.name}")

    document = pymupdf.open(pdf_path)
    extracted_pages = []

    for page_number, page in enumerate(document, start=1):
        page_text = page.get_text("text")

        extracted_pages.append(
            f"\n--- Page {page_number} ---\n{page_text}"
        )

    output_text = "\n".join(extracted_pages)

    output_file = OUTPUT_DIR / f"{pdf_path.stem}.txt"
    output_file.write_text(output_text, encoding="utf-8")

    print(f"Pages: {len(document)}")
    print(f"Characters extracted: {len(output_text)}")
    print(f"Saved: {output_file.name}")

    document.close()

print("\nPDF extraction completed!")
