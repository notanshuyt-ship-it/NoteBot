from typing import List, Optional
from fastapi import APIRouter
from pydantic import BaseModel, Field
from backend.app_state import doc_repo, retriever, vector_store
from backend.core.retrieval import build_fts_query, extract_keywords

router = APIRouter(prefix="/api/search", tags=["Search"])


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    collection_ids: Optional[List[str]] = None
    mode: str = "hybrid"  # hybrid | semantic | keyword
    top_k: int = 12


@router.post("")
def search_knowledge(payload: SearchRequest):
    if payload.mode == "semantic":
        results = vector_store.search(
            query=payload.query,
            collection_ids=payload.collection_ids,
            top_k=payload.top_k,
        )
        for r in results:
            r["chunk_id"] = r.get("id")
    elif payload.mode == "keyword":
        kws = extract_keywords(payload.query)
        fts = build_fts_query(kws)
        results = doc_repo.fts_search(fts, collection_ids=payload.collection_ids, limit=payload.top_k) if fts else []
        for r in results:
            r["chunk_id"] = r.get("id")
            r["score"] = round(min(1.0, abs(float(r.get("bm25_score", 0.0))) / 10.0), 4)
    else:
        results = retriever.retrieve(
            query=payload.query,
            collection_ids=payload.collection_ids,
            top_k=payload.top_k,
            relevance_threshold=0.05,
        )

    return {"query": payload.query, "mode": payload.mode, "results": results}
