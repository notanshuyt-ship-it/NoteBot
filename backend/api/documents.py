from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from backend.app_state import doc_repo, ingestion_service, vector_store
from backend.config import settings
from backend.security.file_validation import FileValidationError, ensure_safe_path, validate_upload
from backend.utils.helpers import compute_bytes_sha256, generate_id

router = APIRouter(prefix="/api/documents", tags=["Documents"])


class PageCorrectionRequest(BaseModel):
    corrected_text: str = Field(..., min_length=0)
    reindex: bool = True


class MoveDocumentRequest(BaseModel):
    collection_id: str


def _process_in_background(doc_id: str, is_handwritten: bool) -> None:
    try:
        ingestion_service.process_document(doc_id, is_handwritten=is_handwritten)
    except Exception:
        pass


@router.post("/upload")
async def upload_documents(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    collection_id: str = Form("default"),
    is_handwritten: bool = Form(False),
    process_sync: bool = Form(False),
):
    if not doc_repo.get_collection(collection_id):
        raise HTTPException(status_code=404, detail="Target collection not found.")

    uploaded_results = []
    errors = []

    for up in files:
        try:
            raw_bytes = await up.read()
            sanitized_name, ext = validate_upload(
                up.filename or "untitled",
                raw_bytes,
                settings.max_upload_size_mb,
            )
            sha = compute_bytes_sha256(raw_bytes)
            dup = doc_repo.find_by_sha256(sha, collection_id=collection_id)
            if dup:
                uploaded_results.append(
                    {
                        "document": dup,
                        "duplicate": True,
                        "message": f"Duplicate file already exists in collection as '{dup['original_name']}'.",
                    }
                )
                continue

            doc_id = generate_id("doc")
            stored_name = f"{doc_id}_{sanitized_name}"
            target_path = ensure_safe_path(settings.documents_dir, settings.documents_dir / stored_name)
            target_path.write_bytes(raw_bytes)

            doc = doc_repo.create_document(
                doc_id=doc_id,
                filename=stored_name,
                original_name=sanitized_name,
                file_type=ext,
                file_size=len(raw_bytes),
                sha256=sha,
                collection_id=collection_id,
                file_path=str(target_path),
            )

            if process_sync:
                doc = ingestion_service.process_document(doc_id, is_handwritten=is_handwritten)
            else:
                background_tasks.add_task(_process_in_background, doc_id, is_handwritten)

            uploaded_results.append({"document": doc, "duplicate": False, "message": "Uploaded"})
        except FileValidationError as fve:
            errors.append({"filename": up.filename, "error": str(fve)})
        except Exception as exc:
            errors.append({"filename": up.filename, "error": str(exc)})

    return {"uploaded": uploaded_results, "errors": errors}


@router.get("")
def list_documents(
    collection_id: Optional[str] = None,
    file_type: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
):
    docs = doc_repo.list_documents(
        collection_id=collection_id,
        file_type=file_type,
        status=status,
        search=search,
    )
    return {"documents": docs}


@router.get("/{doc_id}")
def get_document_detail(doc_id: str):
    doc = doc_repo.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    pages = doc_repo.get_pages(doc_id)
    chunks = doc_repo.get_chunks(doc_id)
    return {"document": doc, "pages": pages, "chunks": chunks}


@router.put("/{doc_id}/pages/{page_number}")
def update_page_text(doc_id: str, page_number: int, payload: PageCorrectionRequest):
    doc = doc_repo.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    ok = doc_repo.update_page_corrected_text(doc_id, page_number, payload.corrected_text)
    if not ok:
        raise HTTPException(status_code=404, detail="Page not found.")
    if payload.reindex:
        doc = ingestion_service.reindex_document_from_pages(doc_id)
    return {"document": doc, "pages": doc_repo.get_pages(doc_id)}


@router.post("/{doc_id}/reprocess")
def reprocess_document(
    doc_id: str,
    background_tasks: BackgroundTasks,
    is_handwritten: bool = False,
    process_sync: bool = False,
):
    doc = doc_repo.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if process_sync:
        updated = ingestion_service.process_document(doc_id, is_handwritten=is_handwritten)
        return {"document": updated}
    background_tasks.add_task(_process_in_background, doc_id, is_handwritten)
    return {"document": doc, "queued": True}


@router.post("/{doc_id}/move")
def move_document(doc_id: str, payload: MoveDocumentRequest):
    if not doc_repo.get_document(doc_id):
        raise HTTPException(status_code=404, detail="Document not found.")
    if not doc_repo.get_collection(payload.collection_id):
        raise HTTPException(status_code=404, detail="Target collection not found.")
    doc_repo.move_document(doc_id, payload.collection_id)
    vector_store.update_document_collection(doc_id, payload.collection_id)
    return {"document": doc_repo.get_document(doc_id)}


@router.delete("/{doc_id}")
def delete_document(doc_id: str):
    doc = doc_repo.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    vector_store.delete_document_chunks(doc_id)
    doc_repo.delete_document(doc_id)

    for path_str in (doc.get("file_path"), str(settings.extracted_text_dir / f"{doc_id}.txt")):
        if path_str:
            p = Path(path_str)
            if p.exists():
                try:
                    p.unlink()
                except OSError:
                    pass
    return {"deleted": True}
