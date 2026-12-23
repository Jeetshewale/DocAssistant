from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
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


def _has_page_break(element) -> bool:
    # A manual page break is <w:br w:type="page"/> somewhere inside the paragraph.
    return any(br.get(qn("w:type")) == "page" for br in element.iter(qn("w:br")))


def _table_lines(table: Table) -> list[str]:
    lines = []
    for row in table.rows:
        cells: list[str] = []
        for cell in row.cells:
            text = " ".join(cell.text.split())
            # merged cells repeat the same text, so skip exact repeats
            if text and (not cells or text != cells[-1]):
                cells.append(text)
        if cells:
            lines.append(" | ".join(cells))
    return lines


def parse_docx(path: str | Path) -> list[Page]:
    doc = Document(str(path))
    pages: list[list[str]] = [[]]
    # Walk the body in order: paragraphs AND tables (doc.paragraphs skips tables).
    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:p"):
            text = Paragraph(child, doc).text.strip()
            if text:
                pages[-1].append(text)
            if _has_page_break(child):
                pages.append([])
        elif child.tag == qn("w:tbl"):
            pages[-1].extend(_table_lines(Table(child, doc)))
    result = [
        Page(number, "\n".join(lines))
        for number, lines in enumerate(pages, start=1)
        if lines
    ]
    if not result:
        raise ValueError("no text found")
    return result
