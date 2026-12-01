from pathlib import Path
from typing import Any, Dict, List, Optional
from backend.config import settings
from backend.database.document_repository import DocumentRepository
from backend.database.vector_store import LocalVectorStore
from backend.ingestion.chunker import chunk_pages
from backend.ingestion.docx_extractor import extract_docx_pages
from backend.ingestion.handwriting_ocr import handwriting_ocr
from backend.ingestion.image_processor import is_image_unreadable, preprocess_document_image
from backend.ingestion.ocr_engine import ocr_engine
from backend.ingestion.pdf_extractor import extract_pdf_pages
from backend.ingestion.pptx_extractor import extract_pptx_pages
from backend.ingestion.text_cleaner import clean_extracted_text
from backend.ingestion.xlsx_extractor import extract_csv_pages, extract_text_pages, extract_xlsx_pages
from backend.security.file_validation import IMAGE_EXTENSIONS
from backend.utils.logging import get_logger

logger = get_logger(__name__)


class DocumentIngestionService:
    def __init__(self, repo: DocumentRepository, vector_store: LocalVectorStore) -> None:
        self.repo = repo
        self.vector_store = vector_store

    def _extract_image_pages(self, file_path: Path, is_handwritten: bool = False) -> List[Dict[str, Any]]:
        preprocessed_pages = preprocess_document_image(file_path, preprocess=settings.ocr_preprocess)
        pages: List[Dict[str, Any]] = []
        for idx, (bgr, gray) in enumerate(preprocessed_pages, start=1):
            unreadable, reason = is_image_unreadable(gray)
            if unreadable:
                pages.append(
                    {
                        "page_number": idx,
                        "section_heading": f"Page {idx} (Unreadable)",
                        "raw_text": "",
                        "ocr_confidence": 0.0,
                        "extraction_method": "handwriting_ocr" if is_handwritten else "image_ocr",
                        "needs_review": True,
                        "warning": reason,
                    }
                )
                continue

            if is_handwritten:
                res = handwriting_ocr.recognize_handwriting(gray, bgr=bgr)
            else:
                res = ocr_engine.recognize(gray)

            cleaned = clean_extracted_text(res.text)
            heading = cleaned.splitlines()[0][:80] if cleaned else f"Image Page {idx}"
            pages.append(
                {
                    "page_number": idx,
                    "section_heading": heading,
                    "raw_text": cleaned,
                    "ocr_confidence": res.confidence,
                    "extraction_method": res.engine,
                    "needs_review": res.needs_review,
                }
            )
        return pages

    def process_document(self, doc_id: str, is_handwritten: bool = False) -> Dict[str, Any]:
        doc = self.repo.get_document(doc_id)
        if not doc:
            raise ValueError(f"Document {doc_id} not found.")

        file_path = Path(doc["file_path"])
        ext = doc["file_type"].lower()

        try:
            if ext in IMAGE_EXTENSIONS:
                self.repo.update_document_status(doc_id, "Running OCR")
                pages = self._extract_image_pages(file_path, is_handwritten=is_handwritten)
            elif ext == ".pdf":
                self.repo.update_document_status(doc_id, "Extracting text")
                pages = extract_pdf_pages(file_path)
            elif ext == ".docx":
                self.repo.update_document_status(doc_id, "Extracting text")
                pages = extract_docx_pages(file_path)
            elif ext == ".pptx":
                self.repo.update_document_status(doc_id, "Extracting text")
                pages = extract_pptx_pages(file_path)
            elif ext == ".xlsx":
                self.repo.update_document_status(doc_id, "Extracting text")
                pages = extract_xlsx_pages(file_path)
            elif ext == ".csv":
                self.repo.update_document_status(doc_id, "Extracting text")
                pages = extract_csv_pages(file_path)
            elif ext in (".txt", ".md"):
                self.repo.update_document_status(doc_id, "Extracting text")
                pages = extract_text_pages(file_path)
            else:
                raise ValueError(f"Unsupported file type: {ext}")

            self.repo.replace_pages(doc_id, pages)

            # Save extracted text mirror locally
            combined_text = "\n\n".join(
                f"--- Page {p['page_number']} ---\n{p.get('raw_text', '')}" for p in pages
            )
            extracted_file = settings.extracted_text_dir / f"{doc_id}.txt"
            extracted_file.write_text(combined_text, encoding="utf-8")

            total_chars = sum(len(p.get("raw_text", "")) for p in pages)
            ocr_confs = [p["ocr_confidence"] for p in pages if p.get("ocr_confidence") is not None]
            avg_conf: Optional[float] = round(sum(ocr_confs) / len(ocr_confs), 4) if ocr_confs else None
            needs_review = any(bool(p.get("needs_review")) for p in pages)
            methods = sorted({p.get("extraction_method", "") for p in pages if p.get("extraction_method")})
            extraction_method = ", ".join(methods) if methods else ext.lstrip(".")

            self.repo.update_document_status(
                doc_id,
                "Generating embeddings",
                page_count=len(pages),
                char_count=total_chars,
                ocr_confidence=avg_conf,
                needs_review=needs_review,
                extraction_method=extraction_method,
            )

            chunks = chunk_pages(
                pages=pages,
                document_id=doc_id,
                document_name=doc["original_name"],
                collection_id=doc["collection_id"],
            )
            self.repo.replace_chunks(doc_id, doc["original_name"], chunks)
            self.vector_store.delete_document_chunks(doc_id)
            if chunks:
                self.vector_store.upsert_chunks(chunks)

            self.repo.update_document_status(
                doc_id,
                "Indexed successfully",
                page_count=len(pages),
                char_count=total_chars,
                ocr_confidence=avg_conf,
                needs_review=needs_review,
                extraction_method=extraction_method,
            )
            return self.repo.get_document(doc_id)  # type: ignore[return-value]

        except Exception as exc:
            logger.exception(f"Failed processing document {doc_id}")
            self.repo.update_document_status(
                doc_id,
                "Processing failed",
                error_message=str(exc),
            )
            raise

    def reindex_document_from_pages(self, doc_id: str) -> Dict[str, Any]:
        """Re-chunk and re-embed a document after user OCR corrections."""
        doc = self.repo.get_document(doc_id)
        if not doc:
            raise ValueError(f"Document {doc_id} not found.")
        pages = self.repo.get_pages(doc_id)
        self.repo.update_document_status(doc_id, "Generating embeddings")
        chunks = chunk_pages(
            pages=pages,
            document_id=doc_id,
            document_name=doc["original_name"],
            collection_id=doc["collection_id"],
        )
        self.repo.replace_chunks(doc_id, doc["original_name"], chunks)
        self.vector_store.delete_document_chunks(doc_id)
        if chunks:
            self.vector_store.upsert_chunks(chunks)

        total_chars = sum(
            len((p.get("corrected_text") if p.get("corrected_text") is not None else p.get("raw_text", "")) or "")
            for p in pages
        )
        needs_review = any(bool(p.get("needs_review")) for p in pages)
        self.repo.update_document_status(
            doc_id,
            "Indexed successfully",
            char_count=total_chars,
            needs_review=needs_review,
        )
        return self.repo.get_document(doc_id)  # type: ignore[return-value]
