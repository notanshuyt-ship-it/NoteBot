import fitz
from docx import Document as DocxDocument
from openpyxl import Workbook
from pptx import Presentation
from backend.ingestion.docx_extractor import extract_docx_pages
from backend.ingestion.pdf_extractor import extract_pdf_pages
from backend.ingestion.pptx_extractor import extract_pptx_pages
from backend.ingestion.xlsx_extractor import extract_csv_pages, extract_text_pages, extract_xlsx_pages
from backend.ingestion.chunker import chunk_pages


def test_20_page_pdf_preserves_page_references(tmp_path):
    pdf_path = tmp_path / "twenty_pages.pdf"
    doc = fitz.open()
    for i in range(1, 21):
        page = doc.new_page()
        page.insert_text((72, 72), f"Chapter {i}\nThis is unique content on page {i} about topic_{i}.")
    doc.save(str(pdf_path))
    doc.close()

    pages = extract_pdf_pages(pdf_path)
    assert len(pages) == 20
    assert pages[0]["page_number"] == 1
    assert pages[19]["page_number"] == 20
    assert "topic_20" in pages[19]["raw_text"]

    chunks = chunk_pages(pages, document_id="doc_1", document_name="twenty_pages.pdf", collection_id="default")
    page_nums = {c["page_number"] for c in chunks}
    assert 1 in page_nums and 20 in page_nums


def test_docx_pptx_xlsx_csv_txt_extractors(tmp_path):
    # DOCX
    docx_p = tmp_path / "notes.docx"
    d = DocxDocument()
    d.add_heading("Thermodynamics", level=1)
    d.add_paragraph("First law of thermodynamics states energy is conserved.")
    d.save(str(docx_p))
    docx_pages = extract_docx_pages(docx_p)
    assert "energy is conserved" in docx_pages[0]["raw_text"]

    # PPTX
    pptx_p = tmp_path / "slides.pptx"
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Optics"
    slide.placeholders[1].text = "Snell's law relates angles of incidence and refraction."
    prs.save(str(pptx_p))
    pptx_pages = extract_pptx_pages(pptx_p)
    assert "Snell's law" in pptx_pages[0]["raw_text"]

    # XLSX
    xlsx_p = tmp_path / "data.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Constants"
    ws.append(["Constant", "Value"])
    ws.append(["Speed of light", "3e8 m/s"])
    wb.save(str(xlsx_p))
    xlsx_pages = extract_xlsx_pages(xlsx_p)
    assert "3e8 m/s" in xlsx_pages[0]["raw_text"]

    # CSV & MD
    csv_p = tmp_path / "table.csv"
    csv_p.write_text("Element,Symbol\nIron,Fe\n", encoding="utf-8")
    assert "Iron | Fe" in extract_csv_pages(csv_p)[0]["raw_text"]

    md_p = tmp_path / "readme.md"
    md_p.write_text("# Corrosion\nCorrosion is the gradual destruction of metals.", encoding="utf-8")
    md_pages = extract_text_pages(md_p)
    assert md_pages[0]["section_heading"] == "Corrosion"
