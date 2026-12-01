from pathlib import Path
from typing import Any, Dict, List
from pptx import Presentation
from backend.ingestion.text_cleaner import clean_extracted_text


def extract_pptx_pages(file_path: Path) -> List[Dict[str, Any]]:
    """Extract text slide-by-slide from a PowerPoint (.pptx) file."""
    prs = Presentation(str(file_path))
    pages: List[Dict[str, Any]] = []

    for idx, slide in enumerate(prs.slides, start=1):
        title = ""
        lines: List[str] = []
        if slide.shapes.title and slide.shapes.title.text:
            title = slide.shapes.title.text.strip()

        for shape in slide.shapes:
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    t = p.text.strip()
                    if t:
                        lines.append(t)
            if shape.has_table:
                for row in shape.table.rows:
                    cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                    if any(cells):
                        lines.append(" | ".join(cells))

        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                lines.append(f"[Speaker Notes]\n{notes}")

        pages.append(
            {
                "page_number": idx,
                "section_heading": title or f"Slide {idx}",
                "raw_text": clean_extracted_text("\n".join(lines)),
                "ocr_confidence": None,
                "extraction_method": "pptx",
                "needs_review": False,
            }
        )
    return pages
