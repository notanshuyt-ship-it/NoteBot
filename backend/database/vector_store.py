from pathlib import Path
from typing import Any, Dict, List, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from backend.config import settings
from backend.utils.logging import get_logger

logger = get_logger(__name__)


class LocalVectorStore:
    """
    Local ChromaDB + local SentenceTransformer embedding store.
    Lazy-loads the embedding model and never uses online inference APIs.
    """

    def __init__(
        self,
        persist_dir: Optional[Path] = None,
        model_name: Optional[str] = None,
    ) -> None:
        self.persist_dir = persist_dir or (settings.database_dir / "chroma")
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.model_name = model_name or settings.embedding_model
        self._embedder = None
        self._client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=ChromaSettings(anonymized_telemetry=False, allow_reset=True),
        )
        self._collection = self._client.get_or_create_collection(
            name="local_brain_chunks",
            metadata={"hnsw:space": "cosine"},
        )

    def _resolve_local_model_path(self) -> str:
        """Prefer a model stored inside local_models/ if present."""
        slug = self.model_name.replace("/", "--")
        candidates = [
            settings.local_models_dir / "embeddings" / slug,
            settings.local_models_dir / "embeddings" / Path(self.model_name).name,
            settings.local_models_dir / Path(self.model_name).name,
        ]
        for cand in candidates:
            if cand.exists() and any(cand.iterdir()):
                return str(cand)
        return self.model_name

    def _get_embedder(self):
        if self._embedder is None:
            from sentence_transformers import SentenceTransformer

            target = self._resolve_local_model_path()
            logger.info(f"Loading local embedding model: {target}")
            try:
                # First try strictly offline from local cache / local_models
                self._embedder = SentenceTransformer(target, local_files_only=True)
            except Exception as offline_err:
                if settings.offline_verification_mode:
                    raise RuntimeError(
                        f"Embedding model '{self.model_name}' is not available locally and Offline Verification Mode is enabled. "
                        f"Run setup to download it into {settings.local_models_dir / 'embeddings'} first."
                    ) from offline_err
                logger.warning(f"Local cache miss for {target}; attempting initial download.")
                self._embedder = SentenceTransformer(target)
        return self._embedder

    def is_model_ready(self) -> Dict[str, Any]:
        target = self._resolve_local_model_path()
        if Path(target).exists():
            return {"ready": True, "source": target, "mode": "local_dir"}
        try:
            from huggingface_hub import try_to_load_from_cache

            cached = try_to_load_from_cache(self.model_name, "config.json")
            return {
                "ready": cached is not None,
                "source": self.model_name,
                "mode": "hf_cache" if cached else "not_downloaded",
            }
        except Exception:
            return {"ready": False, "source": self.model_name, "mode": "unknown"}

    def embed_texts(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        if not texts:
            return []
        model = self._get_embedder()
        embeddings = model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        return embeddings.tolist()

    def upsert_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        if not chunks:
            return
        ids = [c["id"] for c in chunks]
        docs = [c["content"] for c in chunks]
        metadatas = [
            {
                "document_id": c["document_id"],
                "document_name": c.get("document_name", ""),
                "collection_id": c["collection_id"],
                "page_number": int(c.get("page_number", 1)),
                "section_heading": str(c.get("section_heading", ""))[:200],
                "extraction_method": str(c.get("extraction_method", "")),
                "source_location": str(c.get("source_location", "")),
            }
            for c in chunks
        ]
        embeddings = self.embed_texts(docs)
        self._collection.upsert(
            ids=ids,
            documents=docs,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def delete_document_chunks(self, document_id: str) -> None:
        try:
            self._collection.delete(where={"document_id": document_id})
        except Exception as e:
            logger.warning(f"Chroma delete warning for {document_id}: {e}")

    def update_document_collection(self, document_id: str, collection_id: str) -> None:
        try:
            res = self._collection.get(where={"document_id": document_id}, include=["metadatas"])
            ids = res.get("ids") or []
            metas = res.get("metadatas") or []
            if ids and metas:
                updated = []
                for m in metas:
                    nm = dict(m)
                    nm["collection_id"] = collection_id
                    updated.append(nm)
                self._collection.update(ids=ids, metadatas=updated)
        except Exception as e:
            logger.warning(f"Chroma collection update warning for {document_id}: {e}")

    def search(
        self,
        query: str,
        collection_ids: Optional[List[str]] = None,
        top_k: int = 8,
    ) -> List[Dict[str, Any]]:
        count = self._collection.count()
        if count == 0 or not query.strip():
            return []

        query_emb = self.embed_texts([query])[0]
        where_filter = None
        if collection_ids:
            if len(collection_ids) == 1:
                where_filter = {"collection_id": collection_ids[0]}
            else:
                where_filter = {"collection_id": {"$in": collection_ids}}

        n_results = min(top_k, count)
        res = self._collection.query(
            query_embeddings=[query_emb],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        ids = (res.get("ids") or [[]])[0]
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]

        results: List[Dict[str, Any]] = []
        for idx, cid in enumerate(ids):
            dist = float(dists[idx]) if idx < len(dists) else 1.0
            # Cosine distance in [0, 2] -> similarity in [0, 1]
            similarity = max(0.0, min(1.0, 1.0 - dist))
            meta = metas[idx] if idx < len(metas) else {}
            results.append(
                {
                    "id": cid,
                    "content": docs[idx] if idx < len(docs) else "",
                    "score": similarity,
                    **meta,
                }
            )
        return results

    def reset(self) -> None:
        self._client.delete_collection("local_brain_chunks")
        self._collection = self._client.get_or_create_collection(
            name="local_brain_chunks",
            metadata={"hnsw:space": "cosine"},
        )
