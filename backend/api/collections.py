from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.app_state import doc_repo, vector_store

router = APIRouter(prefix="/api/collections", tags=["Collections"])


class CollectionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    description: str = Field(default="", max_length=300)


class CollectionRename(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    description: str | None = None


@router.get("")
def list_collections():
    return {"collections": doc_repo.list_collections()}


@router.post("")
def create_collection(payload: CollectionCreate):
    try:
        col = doc_repo.create_collection(payload.name, payload.description)
        return {"collection": col}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not create collection: {e}")


@router.patch("/{collection_id}")
def rename_collection(collection_id: str, payload: CollectionRename):
    updated = doc_repo.rename_collection(collection_id, payload.name, payload.description)
    if not updated:
        raise HTTPException(status_code=404, detail="Collection not found.")
    return {"collection": updated}


@router.delete("/{collection_id}")
def delete_collection(collection_id: str):
    if collection_id == "default":
        raise HTTPException(status_code=400, detail="Cannot delete the default General collection.")
    docs = doc_repo.list_documents(collection_id=collection_id)
    for d in docs:
        vector_store.delete_document_chunks(d["id"])
    deleted = doc_repo.delete_collection(collection_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Collection not found.")
    return {"deleted": True}
