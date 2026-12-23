from pathlib import Path

from docx import Document

from docassist.documents.parsers import parse_docx, parse_pdf

FIXTURES = Path(__file__).parent / "fixtures"


def test_pdf_pages_and_text():
    pages = parse_pdf(FIXTURES / "sample.pdf")
    assert [p.number for p in pages] == [1, 2, 3]
    assert "vacation" in pages[0].text.lower()
    assert "sick" in pages[1].text.lower()


def test_docx_splits_into_pages_at_page_breaks():
    pages = parse_docx(FIXTURES / "sample.docx")
    assert [p.number for p in pages] == [1, 2, 3]
    all_text = "\n".join(p.text for p in pages)
    assert "Section 1: Vacation" in all_text
    assert pages[0].text.startswith("Acme Test Co: Employee Handbook")


def test_docx_reads_tables_and_splits_on_page_breaks(tmp_path):
    doc = Document()
    doc.add_paragraph("Leave rules")
    table = doc.add_table(rows=2, cols=3)
    table.rows[0].cells[0].text = "Type"
    table.rows[0].cells[1].text = "Days"
    table.rows[0].cells[2].text = "Notes"
    table.rows[1].cells[0].text = "Sick leave"
    table.rows[1].cells[1].text = "8"
    table.rows[1].cells[2].text = "Doctor's note after 2 days"
    doc.add_page_break()
    doc.add_paragraph("Travel rules")
    path = tmp_path / "t.docx"
    doc.save(path)

    pages = parse_docx(path)

    assert [p.number for p in pages] == [1, 2]
    assert "Sick leave | 8 | Doctor's note after 2 days" in pages[0].text
    assert pages[1].text == "Travel rules"
