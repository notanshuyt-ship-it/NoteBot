from pathlib import Path
from typing import Any, Dict, List
from docx import Document
from backend.ingestion.text_cleaner import clean_extracted_text


def extract_docx_pages(file_path: Path) -> List[Dict[str, Any]]:
    """
    Extract paragraphs, headings, and tables from a Word (.docx) document.
    Groups content into logical sections/pages.
    """
    doc = Document(str(file_path))
    sections: List[Dict[str, Any]] = []
    current_heading = "Document"
    current_lines: List[str] = []
    page_num = 1

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style_name = (para.style.name or "").lower() if para.style else ""
        if "heading" in style_name or "title" in style_name:
            if current_lines:
                sections.append(
                    {
                        "page_number": page_num,
                        "section_heading": current_heading,
                        "raw_text": clean_extracted_text("\n".join(current_lines)),
                        "ocr_confidence": None,
                        "extraction_method": "docx",
                        "needs_review": False,
                    }
                )
                page_num += 1
                current_lines = []
            current_heading = text[:120]
            current_lines.append(text)
        else:
            current_lines.append(text)

    # Extract tables
    for t_idx, table in enumerate(doc.tables, start=1):
        table_rows = []
        for row in table.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            if any(cells):
                table_rows.append(" | ".join(cells))
        if table_rows:
            current_lines.append(f"\n[Table {t_idx}]\n" + "\n".join(table_rows))

    if current_lines or not sections:
        sections.append(
            {
                "page_number": page_num,
                "section_heading": current_heading,
                "raw_text": clean_extracted_text("\n".join(current_lines)),
                "ocr_confidence": None,
                "extraction_method": "docx",
                "needs_review": False,
            }
        )

    return sections
