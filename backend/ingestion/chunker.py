import hashlib
import re
from typing import Any, Dict, List
from backend.config import settings
from backend.utils.helpers import generate_id


def _split_sentences(paragraph: str) -> List[str]:
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"\(\[])", paragraph.strip())
    return [s.strip() for s in sentences if s.strip()]


def chunk_pages(
    pages: List[Dict[str, Any]],
    document_id: str,
    document_name: str,
    collection_id: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> List[Dict[str, Any]]:
    """
    Intelligent chunker that preserves paragraph and sentence boundaries,
    headings, page references, and avoids duplicate chunks.
    """
    max_chars = chunk_size or settings.chunk_size
    overlap = chunk_overlap if chunk_overlap is not None else settings.chunk_overlap

    chunks: List[Dict[str, Any]] = []
    seen_hashes: set[str] = set()
    chunk_idx = 0

    for page in pages:
        page_num = int(page.get("page_number", 1))
        heading = str(page.get("section_heading", "")).strip()
        extraction_method = str(page.get("extraction_method", "text"))
        text = (page.get("corrected_text") if page.get("corrected_text") is not None else page.get("raw_text", "")) or ""
        text = text.strip()
        if not text:
            continue

        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        buffer = ""

        def flush_buffer(buf: str) -> None:
            nonlocal chunk_idx
            cleaned = buf.strip()
            if not cleaned:
                return
            content_hash = hashlib.sha256(f"{page_num}:{cleaned}".encode("utf-8")).hexdigest()
            if content_hash in seen_hashes:
                return
            seen_hashes.add(content_hash)
            chunks.append(
                {
                    "id": generate_id("chk"),
                    "document_id": document_id,
                    "document_name": document_name,
                    "collection_id": collection_id,
                    "page_number": page_num,
                    "section_heading": heading,
                    "chunk_index": chunk_idx,
                    "content": cleaned,
                    "extraction_method": extraction_method,
                    "source_location": f"{document_name} | Page {page_num}" + (f" | {heading}" if heading else ""),
                }
            )
            chunk_idx += 1

        for para in paragraphs:
            if len(para) <= max_chars:
                if not buffer:
                    buffer = para
                elif len(buffer) + 2 + len(para) <= max_chars:
                    buffer = f"{buffer}\n\n{para}"
                else:
                    flush_buffer(buffer)
                    # Carry overlap tail from previous buffer
                    tail = buffer[-overlap:].strip() if overlap > 0 and len(buffer) > overlap else ""
                    buffer = f"{tail}\n\n{para}".strip() if tail and len(tail) + 2 + len(para) <= max_chars else para
            else:
                # Paragraph exceeds max_chars -> split by sentences
                if buffer:
                    flush_buffer(buffer)
                    buffer = ""
                sentences = _split_sentences(para)
                for sent in sentences:
                    if len(sent) > max_chars:
                        # Hard-wrap extremely long single sentence
                        for start in range(0, len(sent), max(100, max_chars - overlap)):
                            piece = sent[start : start + max_chars]
                            flush_buffer(piece)
                    elif not buffer:
                        buffer = sent
                    elif len(buffer) + 1 + len(sent) <= max_chars:
                        buffer = f"{buffer} {sent}"
                    else:
                        flush_buffer(buffer)
                        tail = buffer[-overlap:].strip() if overlap > 0 and len(buffer) > overlap else ""
                        buffer = f"{tail} {sent}".strip() if tail and len(tail) + 1 + len(sent) <= max_chars else sent

        if buffer:
            flush_buffer(buffer)

    return chunks
