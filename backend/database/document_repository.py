from pathlib import Path
from typing import Any, Dict, List, Optional
from backend.database.sqlite_db import DB_PATH, db_session
from backend.utils.helpers import generate_id, utc_now_iso


class DocumentRepository:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path

    # ---------------- Collections ----------------
    def list_collections(self) -> List[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT c.*, COUNT(d.id) AS document_count
                FROM collections c
                LEFT JOIN documents d ON d.collection_id = c.id
                GROUP BY c.id
                ORDER BY CASE WHEN c.id = 'default' THEN 0 ELSE 1 END, c.name ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_collection(self, collection_id: str) -> Optional[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM collections WHERE id = ?", (collection_id,)
            ).fetchone()
            return dict(row) if row else None

    def create_collection(self, name: str, description: str = "") -> Dict[str, Any]:
        cid = generate_id("col")
        now = utc_now_iso()
        with db_session(self.db_path) as conn:
            conn.execute(
                "INSERT INTO collections (id, name, description, created_at) VALUES (?, ?, ?, ?)",
                (cid, name.strip(), description.strip(), now),
            )
        return {"id": cid, "name": name.strip(), "description": description.strip(), "created_at": now, "document_count": 0}

    def rename_collection(self, collection_id: str, new_name: str, description: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            if description is not None:
                conn.execute(
                    "UPDATE collections SET name = ?, description = ? WHERE id = ?",
                    (new_name.strip(), description.strip(), collection_id),
                )
            else:
                conn.execute(
                    "UPDATE collections SET name = ? WHERE id = ?",
                    (new_name.strip(), collection_id),
                )
        return self.get_collection(collection_id)

    def delete_collection(self, collection_id: str) -> bool:
        if collection_id == "default":
            raise ValueError("Cannot delete the default General collection.")
        with db_session(self.db_path) as conn:
            cur = conn.execute("DELETE FROM collections WHERE id = ?", (collection_id,))
            return cur.rowcount > 0

    # ---------------- Documents ----------------
    def create_document(
        self,
        doc_id: str,
        filename: str,
        original_name: str,
        file_type: str,
        file_size: int,
        sha256: str,
        collection_id: str,
        file_path: str,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    id, filename, original_name, file_type, file_size, sha256,
                    collection_id, file_path, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Uploaded', ?, ?)
                """,
                (doc_id, filename, original_name, file_type, file_size, sha256, collection_id, file_path, now, now),
            )
        return self.get_document(doc_id)  # type: ignore[return-value]

    def find_by_sha256(self, sha256: str, collection_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            if collection_id:
                row = conn.execute(
                    "SELECT * FROM documents WHERE sha256 = ? AND collection_id = ?",
                    (sha256, collection_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM documents WHERE sha256 = ?", (sha256,)
                ).fetchone()
            return dict(row) if row else None

    def update_document_status(
        self,
        doc_id: str,
        status: str,
        error_message: str = "",
        page_count: Optional[int] = None,
        char_count: Optional[int] = None,
        ocr_confidence: Optional[float] = None,
        needs_review: Optional[bool] = None,
        extraction_method: Optional[str] = None,
    ) -> None:
        fields = ["status = ?", "error_message = ?", "updated_at = ?"]
        params: List[Any] = [status, error_message, utc_now_iso()]

        if page_count is not None:
            fields.append("page_count = ?")
            params.append(page_count)
        if char_count is not None:
            fields.append("char_count = ?")
            params.append(char_count)
        if ocr_confidence is not None:
            fields.append("ocr_confidence = ?")
            params.append(ocr_confidence)
        if needs_review is not None:
            fields.append("needs_review = ?")
            params.append(1 if needs_review else 0)
        if extraction_method is not None:
            fields.append("extraction_method = ?")
            params.append(extraction_method)

        params.append(doc_id)
        with db_session(self.db_path) as conn:
            conn.execute(f"UPDATE documents SET {', '.join(fields)} WHERE id = ?", params)

    def move_document(self, doc_id: str, collection_id: str) -> None:
        with db_session(self.db_path) as conn:
            conn.execute(
                "UPDATE documents SET collection_id = ?, updated_at = ? WHERE id = ?",
                (collection_id, utc_now_iso(), doc_id),
            )
            conn.execute(
                "UPDATE chunks SET collection_id = ? WHERE document_id = ?",
                (collection_id, doc_id),
            )
            conn.execute(
                "UPDATE chunks_fts SET collection_id = ? WHERE document_id = ?",
                (collection_id, doc_id),
            )

    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT d.*, c.name AS collection_name,
                       (SELECT COUNT(*) FROM chunks k WHERE k.document_id = d.id) AS chunk_count
                FROM documents d
                LEFT JOIN collections c ON c.id = d.collection_id
                WHERE d.id = ?
                """,
                (doc_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_documents(
        self,
        collection_id: Optional[str] = None,
        file_type: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = """
            SELECT d.*, c.name AS collection_name,
                   (SELECT COUNT(*) FROM chunks k WHERE k.document_id = d.id) AS chunk_count
            FROM documents d
            LEFT JOIN collections c ON c.id = d.collection_id
            WHERE 1=1
        """
        params: List[Any] = []
        if collection_id:
            query += " AND d.collection_id = ?"
            params.append(collection_id)
        if file_type:
            query += " AND LOWER(d.file_type) = LOWER(?)"
            params.append(file_type)
        if status:
            query += " AND d.status = ?"
            params.append(status)
        if search:
            query += " AND LOWER(d.original_name) LIKE ?"
            params.append(f"%{search.lower()}%")
        query += " ORDER BY d.created_at DESC"
        with db_session(self.db_path) as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def delete_document(self, doc_id: str) -> bool:
        with db_session(self.db_path) as conn:
            conn.execute("DELETE FROM chunks_fts WHERE document_id = ?", (doc_id,))
            cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            return cur.rowcount > 0

    # ---------------- Pages ----------------
    def replace_pages(self, doc_id: str, pages: List[Dict[str, Any]]) -> None:
        with db_session(self.db_path) as conn:
            conn.execute("DELETE FROM document_pages WHERE document_id = ?", (doc_id,))
            for p in pages:
                conn.execute(
                    """
                    INSERT INTO document_pages (
                        id, document_id, page_number, section_heading, raw_text,
                        corrected_text, ocr_confidence, extraction_method, needs_review
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        generate_id("pg"),
                        doc_id,
                        p["page_number"],
                        p.get("section_heading", ""),
                        p.get("raw_text", ""),
                        p.get("corrected_text"),
                        p.get("ocr_confidence"),
                        p.get("extraction_method", ""),
                        1 if p.get("needs_review") else 0,
                    ),
                )

    def get_pages(self, doc_id: str) -> List[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM document_pages WHERE document_id = ? ORDER BY page_number ASC",
                (doc_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_page_corrected_text(self, doc_id: str, page_number: int, corrected_text: str) -> bool:
        with db_session(self.db_path) as conn:
            cur = conn.execute(
                """
                UPDATE document_pages
                SET corrected_text = ?, needs_review = 0
                WHERE document_id = ? AND page_number = ?
                """,
                (corrected_text, doc_id, page_number),
            )
            return cur.rowcount > 0

    # ---------------- Chunks & FTS5 ----------------
    def replace_chunks(self, doc_id: str, document_name: str, chunks: List[Dict[str, Any]]) -> None:
        with db_session(self.db_path) as conn:
            conn.execute("DELETE FROM chunks WHERE document_id = ?", (doc_id,))
            conn.execute("DELETE FROM chunks_fts WHERE document_id = ?", (doc_id,))
            for ch in chunks:
                conn.execute(
                    """
                    INSERT INTO chunks (
                        id, document_id, collection_id, page_number, section_heading,
                        chunk_index, content, extraction_method, source_location
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ch["id"],
                        doc_id,
                        ch["collection_id"],
                        ch["page_number"],
                        ch.get("section_heading", ""),
                        ch["chunk_index"],
                        ch["content"],
                        ch.get("extraction_method", ""),
                        ch.get("source_location", ""),
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO chunks_fts (
                        chunk_id, document_id, collection_id, document_name, section_heading, content
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ch["id"],
                        doc_id,
                        ch["collection_id"],
                        document_name,
                        ch.get("section_heading", ""),
                        ch["content"],
                    ),
                )

    def get_chunks(self, doc_id: str) -> List[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM chunks WHERE document_id = ? ORDER BY chunk_index ASC",
                (doc_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_chunks_by_ids(self, chunk_ids: List[str]) -> List[Dict[str, Any]]:
        if not chunk_ids:
            return []
        placeholders = ",".join("?" for _ in chunk_ids)
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                f"""
                SELECT k.*, d.original_name AS document_name, d.file_type
                FROM chunks k
                JOIN documents d ON d.id = k.document_id
                WHERE k.id IN ({placeholders})
                """,
                chunk_ids,
            ).fetchall()
            return [dict(r) for r in rows]

    def fts_search(
        self,
        fts_query: str,
        collection_ids: Optional[List[str]] = None,
        limit: int = 12,
    ) -> List[Dict[str, Any]]:
        if not fts_query.strip():
            return []
        with db_session(self.db_path) as conn:
            base_sql = """
                SELECT k.*, d.original_name AS document_name, d.file_type,
                       bm25(chunks_fts) AS bm25_score
                FROM chunks_fts
                JOIN chunks k ON k.id = chunks_fts.chunk_id
                JOIN documents d ON d.id = k.document_id
                WHERE chunks_fts MATCH ?
            """
            params: List[Any] = [fts_query]
            if collection_ids:
                placeholders = ",".join("?" for _ in collection_ids)
                base_sql += f" AND k.collection_id IN ({placeholders})"
                params.extend(collection_ids)
            base_sql += " ORDER BY bm25_score ASC LIMIT ?"
            params.append(limit)
            rows = conn.execute(base_sql, params).fetchall()
            return [dict(r) for r in rows]

    # ---------------- Stats ----------------
    def get_dashboard_stats(self) -> Dict[str, Any]:
        with db_session(self.db_path) as conn:
            doc_stats = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_documents,
                    COALESCE(SUM(page_count), 0) AS total_pages,
                    COALESCE(SUM(char_count), 0) AS total_characters,
                    COALESCE(SUM(file_size), 0) AS total_size_bytes,
                    SUM(CASE WHEN status = 'Indexed successfully' THEN 1 ELSE 0 END) AS indexed_documents,
                    SUM(CASE WHEN needs_review = 1 THEN 1 ELSE 0 END) AS needs_review_count
                FROM documents
                """
            ).fetchone()
            col_count = conn.execute("SELECT COUNT(*) AS cnt FROM collections").fetchone()["cnt"]
            chunk_count = conn.execute("SELECT COUNT(*) AS cnt FROM chunks").fetchone()["cnt"]
            recent_docs = conn.execute(
                """
                SELECT d.id, d.original_name, d.file_type, d.file_size, d.status, d.page_count,
                       d.created_at, c.name AS collection_name
                FROM documents d
                LEFT JOIN collections c ON c.id = d.collection_id
                ORDER BY d.created_at DESC
                LIMIT 5
                """
            ).fetchall()
            return {
                "total_documents": doc_stats["total_documents"],
                "indexed_documents": doc_stats["indexed_documents"] or 0,
                "total_pages": doc_stats["total_pages"],
                "total_characters": doc_stats["total_characters"],
                "total_size_bytes": doc_stats["total_size_bytes"],
                "total_chunks": chunk_count,
                "total_collections": col_count,
                "needs_review_count": doc_stats["needs_review_count"] or 0,
                "recent_documents": [dict(r) for r in recent_docs],
            }
