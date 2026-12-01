import csv
from pathlib import Path
from typing import Any, Dict, List
from openpyxl import load_workbook
from backend.ingestion.text_cleaner import clean_extracted_text


def extract_xlsx_pages(file_path: Path) -> List[Dict[str, Any]]:
    """Extract rows sheet-by-sheet from an Excel (.xlsx) workbook."""
    wb = load_workbook(str(file_path), data_only=True, read_only=True)
    pages: List[Dict[str, Any]] = []
    try:
        for idx, sheet_name in enumerate(wb.sheetnames, start=1):
            ws = wb[sheet_name]
            rows_text: List[str] = []
            for row in ws.iter_rows(values_only=True):
                vals = [str(v).strip() if v is not None else "" for v in row]
                if any(vals):
                    rows_text.append(" | ".join(vals))
            pages.append(
                {
                    "page_number": idx,
                    "section_heading": f"Sheet: {sheet_name}",
                    "raw_text": clean_extracted_text("\n".join(rows_text)),
                    "ocr_confidence": None,
                    "extraction_method": "xlsx",
                    "needs_review": False,
                }
            )
    finally:
        wb.close()
    return pages


def extract_csv_pages(file_path: Path) -> List[Dict[str, Any]]:
    rows_text: List[str] = []
    with open(file_path, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            cleaned = [c.strip() for c in row]
            if any(cleaned):
                rows_text.append(" | ".join(cleaned))
    return [
        {
            "page_number": 1,
            "section_heading": file_path.stem,
            "raw_text": clean_extracted_text("\n".join(rows_text)),
            "ocr_confidence": None,
            "extraction_method": "csv",
            "needs_review": False,
        }
    ]


def extract_text_pages(file_path: Path) -> List[Dict[str, Any]]:
    content = file_path.read_text(encoding="utf-8", errors="replace")
    cleaned = clean_extracted_text(content)
    # Detect first markdown heading if present
    heading = file_path.stem
    for line in cleaned.splitlines():
        if line.startswith("#"):
            heading = line.lstrip("#").strip()[:120]
            break
    return [
        {
            "page_number": 1,
            "section_heading": heading,
            "raw_text": cleaned,
            "ocr_confidence": None,
            "extraction_method": file_path.suffix.lower().lstrip("."),
            "needs_review": False,
        }
    ]
