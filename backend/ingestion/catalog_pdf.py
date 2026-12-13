"""Extract native PDF text in a short-lived worker subprocess."""

import sys
from pathlib import Path

import pypdfium2 as pdfium


def extract_pages(source: Path, target: Path) -> None:
    """Write one UTF-8 file per page, preserving empty pages for OCR review."""
    with pdfium.PdfDocument(source) as pdf:
        if not 1 <= len(pdf) <= 2000:
            raise ValueError("Unsupported page count")
        total = 0
        for index in range(len(pdf)):
            page = pdf[index]
            try:
                text_page = page.get_textpage()
                if text_page.count_chars() > 500_000:
                    raise ValueError("Page text limit exceeded")
                content = text_page.get_text_bounded().replace("\x00", "").strip()
                total += len(content)
                if total > 25_000_000:
                    raise ValueError("Document text limit exceeded")
                (target / f"{index + 1}.txt").write_text(content, encoding="utf-8")
            finally:
                page.close()


if __name__ == "__main__":
    extract_pages(Path(sys.argv[1]), Path(sys.argv[2]))
