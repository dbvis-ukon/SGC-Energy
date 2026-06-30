"""Convert all DIN-TS 18599 PDFs in this folder to searchable text files."""
import pdfplumber
from pathlib import Path

src = Path(__file__).parent
out = src / "txt"
out.mkdir(exist_ok=True)

for pdf_path in sorted(src.glob("*.pdf")):
    txt_path = out / (pdf_path.stem + ".txt")
    print(f"Converting {pdf_path.name} ...", end=" ", flush=True)
    with pdfplumber.open(pdf_path) as pdf:
        pages = []
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            pages.append(f"=== Seite {i + 1} ===\n{text}")
    txt_path.write_text("\n\n".join(pages), encoding="utf-8")
    print(f"done ({len(pdf.pages)} Seiten → {txt_path.name})")

print("\nAlle PDFs konvertiert.")
