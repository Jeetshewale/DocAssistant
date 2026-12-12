from dataclasses import dataclass
from pathlib import Path

from docx import Document
from pypdf import PdfReader


@dataclass
class Page:
    number: int
    text: str


def parse_pdf(path: str | Path) -> list[Page]:
    reader = PdfReader(path)
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(Page(number, text))
    if not pages:
        raise ValueError("no extractable text (scanned PDF?)")
    return pages


def parse_docx(path: str | Path) -> list[Page]:
    doc = Document(str(path))
    text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    if not text:
        raise ValueError("no text found")
    return [Page(1, text)]
