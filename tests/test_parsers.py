from pathlib import Path

from docassist.documents.parsers import parse_docx, parse_pdf

FIXTURES = Path(__file__).parent / "fixtures"


def test_pdf_pages_and_text():
    pages = parse_pdf(FIXTURES / "sample.pdf")
    assert [p.number for p in pages] == [1, 2, 3]
    assert "vacation" in pages[0].text.lower()
    assert "sick" in pages[1].text.lower()


def test_docx_is_one_page_with_all_sections():
    pages = parse_docx(FIXTURES / "sample.docx")
    assert len(pages) == 1
    assert "remote" in pages[0].text.lower()
