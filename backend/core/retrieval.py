import re
from typing import Any, Dict, List, Optional
from backend.config import settings
from backend.database.document_repository import DocumentRepository
from backend.database.vector_store import LocalVectorStore

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "as",
    "what", "which", "who", "whom", "whose", "where", "when", "why", "how",
    "do", "does", "did", "can", "could", "should", "would", "will", "and", "or",
    "it", "its", "this", "that", "these", "those", "my", "your", "me", "about",
}


def extract_keywords(query: str) -> List[str]:
    tokens = re.findall(r"[A-Za-z0-9_]+", query.lower())
    return [t for t in tokens if len(t) >= 2 and t not in STOPWORDS]


def build_fts_query(keywords: List[str]) -> str:
    if not keywords:
        return ""
    # OR query for broad recall, ranked by BM25
    safe_tokens = [f'"{k}"' for k in keywords[:10]]
    return " OR ".join(safe_tokens)


class HybridRetriever:
    """
    Combines local semantic vector search (ChromaDB) and local keyword search (SQLite FTS5)
    with collection-level isolation and configurable ranking weights.
    """

    def __init__(self, repo: DocumentRepository, vector_store: LocalVectorStore) -> None:
        self.repo = repo
        self.vector_store = vector_store

    def retrieve(
        self,
        query: str,
        collection_ids: Optional[List[str]] = None,
        top_k: Optional[int] = None,
        relevance_threshold: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        k = top_k or settings.retrieval_top_k
        threshold = relevance_threshold if relevance_threshold is not None else settings.relevance_threshold

        # 1. Semantic Search
        semantic_hits = self.vector_store.search(
            query=query,
            collection_ids=collection_ids,
            top_k=max(k * 2, 10),
        )

        # 2. Keyword Search (FTS5)
        keywords = extract_keywords(query)
        fts_query = build_fts_query(keywords)
        keyword_hits = (
            self.repo.fts_search(fts_query=fts_query, collection_ids=collection_ids, limit=max(k * 2, 10))
            if fts_query
            else []
        )

        # 3. Merge & Normalize Scores
        merged: Dict[str, Dict[str, Any]] = {}

        for hit in semantic_hits:
            cid = hit["id"]
            merged[cid] = {
                "chunk_id": cid,
                "document_id": hit.get("document_id", ""),
                "document_name": hit.get("document_name", ""),
                "collection_id": hit.get("collection_id", ""),
                "page_number": int(hit.get("page_number", 1)),
                "section_heading": hit.get("section_heading", ""),
                "content": hit.get("content", ""),
                "extraction_method": hit.get("extraction_method", ""),
                "source_location": hit.get("source_location", ""),
                "semantic_score": float(hit.get("score", 0.0)),
                "keyword_score": 0.0,
            }

        # Normalize BM25 scores (SQLite FTS5 bm25() returns negative values; more negative = better)
        if keyword_hits:
            raw_bm25 = [abs(float(h.get("bm25_score", 0.0))) for h in keyword_hits]
            max_bm25 = max(raw_bm25) if raw_bm25 else 1.0
            max_bm25 = max(max_bm25, 1e-6)
            for hit in keyword_hits:
                cid = hit["id"]
                norm_kw = min(1.0, abs(float(hit.get("bm25_score", 0.0))) / max_bm25)
                if cid not in merged:
                    merged[cid] = {
                        "chunk_id": cid,
                        "document_id": hit.get("document_id", ""),
                        "document_name": hit.get("document_name", ""),
                        "collection_id": hit.get("collection_id", ""),
                        "page_number": int(hit.get("page_number", 1)),
                        "section_heading": hit.get("section_heading", ""),
                        "content": hit.get("content", ""),
                        "extraction_method": hit.get("extraction_method", ""),
                        "source_location": hit.get("source_location", ""),
                        "semantic_score": 0.0,
                        "keyword_score": norm_kw,
                    }
                else:
                    merged[cid]["keyword_score"] = max(merged[cid]["keyword_score"], norm_kw)

        # 4. Compute Hybrid Score + Lexical Overlap Boost
        ranked: List[Dict[str, Any]] = []
        for item in merged.values():
            content_lower = item["content"].lower()
            overlap = sum(1 for kw in keywords if kw in content_lower)
            overlap_ratio = (overlap / len(keywords)) if keywords else 0.0

            hybrid_score = (
                settings.semantic_weight * item["semantic_score"]
                + settings.keyword_weight * item["keyword_score"]
                + 0.15 * overlap_ratio
            )
            item["overlap_ratio"] = round(overlap_ratio, 4)
            item["score"] = round(min(1.0, hybrid_score), 4)

            if item["score"] >= threshold or overlap_ratio >= 0.4:
                ranked.append(item)

        ranked.sort(key=lambda x: x["score"], reverse=True)
        return ranked[:k]
