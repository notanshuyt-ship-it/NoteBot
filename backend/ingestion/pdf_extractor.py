from pathlib import Path
from typing import Any, Dict, List
import cv2
import fitz  # PyMuPDF
import numpy as np
from backend.ingestion.ocr_engine import ocr_engine
from backend.ingestion.text_cleaner import clean_extracted_text
from backend.utils.logging import get_logger

logger = get_logger(__name__)


def _detect_heading(page: fitz.Page) -> str:
    """Heuristically extract the largest/top heading on a PDF page."""
    try:
        blocks = page.get_text("dict").get("blocks", [])
        best_size = 0.0
        best_text = ""
        for b in blocks:
            for line in b.get("lines", []):
                line_text = "".join(s.get("text", "") for s in line.get("spans", [])).strip()
                if not line_text or len(line_text) > 120:
                    continue
                max_span_size = max((s.get("size", 0.0) for s in line.get("spans", [])), default=0.0)
                if max_span_size > best_size and len(line_text) >= 3:
                    best_size = max_span_size
                    best_text = line_text
        if best_size >= 12.5:
            return best_text
    except Exception:
        pass
    return ""


def extract_pdf_pages(file_path: Path) -> List[Dict[str, Any]]:
    """
    Extract text page-by-page from a PDF using PyMuPDF.
    Automatically runs local OCR on scanned pages that have minimal native text.
    """
    pages: List[Dict[str, Any]] = []
    doc = fitz.open(str(file_path))
    try:
        for idx, page in enumerate(doc):
            page_num = idx + 1
            raw_text = clean_extracted_text(page.get_text("text") or "")
            heading = _detect_heading(page)

            # Check if scanned page (very little selectable text)
            if len(raw_text) < 30 and (len(page.get_images(full=True)) > 0 or len(raw_text) == 0):
                pix = page.get_pixmap(dpi=220)
                img_arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                if pix.n == 4:
                    img_bgr = cv2.cvtColor(img_arr, cv2.COLOR_RGBA2BGR)
                elif pix.n == 3:
                    img_bgr = cv2.cvtColor(img_arr, cv2.COLOR_RGB2BGR)
                else:
                    img_bgr = img_arr

                ocr_res = ocr_engine.recognize(img_bgr)
                cleaned_ocr = clean_extracted_text(ocr_res.text)
                pages.append(
                    {
                        "page_number": page_num,
                        "section_heading": heading or (cleaned_ocr.splitlines()[0][:80] if cleaned_ocr else ""),
                        "raw_text": cleaned_ocr,
                        "ocr_confidence": ocr_res.confidence,
                        "extraction_method": "pdf_ocr",
                        "needs_review": ocr_res.needs_review,
                    }
                )
            else:
                if not heading and raw_text:
                    first_line = raw_text.splitlines()[0].strip()
                    if len(first_line) <= 80:
                        heading = first_line
                pages.append(
                    {
                        "page_number": page_num,
                        "section_heading": heading,
                        "raw_text": raw_text,
                        "ocr_confidence": None,
                        "extraction_method": "pdf_text",
                        "needs_review": False,
                    }
                )
    finally:
        doc.close()

    return pages
