import shutil
import zipfile
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.app_state import doc_repo, ingestion_service, vector_store
from backend.config import settings
from backend.core.local_model_manager import get_hardware_report
from backend.core.ollama_client import ollama_client
from backend.ingestion.ocr_engine import ocr_engine
from backend.security.network_monitor import network_monitor
from backend.utils.helpers import utc_now_iso

router = APIRouter(prefix="/api/settings", tags=["Settings"])


class SettingsUpdate(BaseModel):
    default_ollama_model: Optional[str] = None
    temperature: Optional[float] = None
    max_context_length: Optional[int] = None
    retrieval_top_k: Optional[int] = None
    relevance_threshold: Optional[float] = None
    strict_knowledge_mode: Optional[bool] = None
    ocr_preprocess: Optional[bool] = None
    ocr_confidence_threshold: Optional[float] = None
    ocr_manual_review: Optional[bool] = None
    ocr_language: Optional[str] = None
    offline_verification_mode: Optional[bool] = None
    log_document_contents: Optional[bool] = None


class RestoreBackupRequest(BaseModel):
    backup_filename: str


def _dir_size_bytes(path: Path) -> int:
    total = 0
    if path.exists():
        for p in path.rglob("*"):
            if p.is_file():
                try:
                    total += p.stat().st_size
                except OSError:
                    pass
    return total


@router.get("")
async def get_settings_and_status():
    ollama_status = await ollama_client.get_status()
    backups = sorted(
        [
            {"filename": p.name, "size_bytes": p.stat().st_size}
            for p in settings.backups_dir.glob("*.zip")
        ],
        key=lambda x: x["filename"],
        reverse=True,
    )
    return {
        "settings": {
            "default_ollama_model": settings.default_ollama_model,
            "temperature": settings.temperature,
            "max_context_length": settings.max_context_length,
            "retrieval_top_k": settings.retrieval_top_k,
            "relevance_threshold": settings.relevance_threshold,
            "strict_knowledge_mode": settings.strict_knowledge_mode,
            "ocr_engine": settings.ocr_engine,
            "ocr_language": settings.ocr_language,
            "ocr_preprocess": settings.ocr_preprocess,
            "ocr_confidence_threshold": settings.ocr_confidence_threshold,
            "ocr_manual_review": settings.ocr_manual_review,
            "offline_verification_mode": settings.offline_verification_mode,
            "log_document_contents": settings.log_document_contents,
        },
        "storage": {
            "data_dir": str(settings.data_dir),
            "database_dir": str(settings.database_dir),
            "documents_size_bytes": _dir_size_bytes(settings.documents_dir),
            "database_size_bytes": _dir_size_bytes(settings.database_dir),
            "total_storage_bytes": _dir_size_bytes(settings.data_dir),
        },
        "ollama": ollama_status,
        "ocr": ocr_engine.get_status(),
        "embeddings": vector_store.is_model_ready(),
        "network_monitor": network_monitor.get_report(),
        "hardware": get_hardware_report(),
        "backups": backups,
    }


@router.put("")
def update_settings(payload: SettingsUpdate):
    data = payload.model_dump(exclude_none=True)
    for k, v in data.items():
        if hasattr(settings, k):
            setattr(settings, k, v)

    if "offline_verification_mode" in data:
        if settings.offline_verification_mode:
            network_monitor.enable()
        else:
            network_monitor.disable()

    return {"updated": True, "settings": data}


@router.post("/backup")
def create_local_backup():
    ts = utc_now_iso().replace(":", "-").split(".")[0]
    backup_path = settings.backups_dir / f"local_brain_backup_{ts}.zip"
    with zipfile.ZipFile(backup_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for folder_name in ("documents", "database", "extracted_text"):
            folder = settings.data_dir / folder_name
            if folder.exists():
                for file_path in folder.rglob("*"):
                    if file_path.is_file():
                        arcname = file_path.relative_to(settings.data_dir)
                        zf.write(file_path, arcname=str(arcname))
    return {"backup_filename": backup_path.name, "size_bytes": backup_path.stat().st_size}


@router.post("/restore")
def restore_local_backup(payload: RestoreBackupRequest):
    safe_name = Path(payload.backup_filename).name
    backup_path = settings.backups_dir / safe_name
    if not backup_path.exists():
        raise HTTPException(status_code=404, detail="Backup file not found.")
    with zipfile.ZipFile(backup_path, "r") as zf:
        for member in zf.namelist():
            target = (settings.data_dir / member).resolve()
            if settings.data_dir.resolve() not in target.parents:
                raise HTTPException(status_code=400, detail="Unsafe backup archive path.")
        zf.extractall(settings.data_dir)
    return {"restored": True, "backup_filename": safe_name}


@router.post("/rebuild-index")
def rebuild_full_index():
    vector_store.reset()
    docs = doc_repo.list_documents()
    reindexed = 0
    failed = 0
    for d in docs:
        try:
            ingestion_service.reindex_document_from_pages(d["id"])
            reindexed += 1
        except Exception:
            failed += 1
    return {"reindexed": reindexed, "failed": failed}
