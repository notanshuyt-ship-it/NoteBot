import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from backend.database.sqlite_db import DB_PATH, db_session
from backend.utils.helpers import generate_id, utc_now_iso


class ConversationRepository:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path

    def list_conversations(self, limit: int = 50) -> List[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT c.*, (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count
                FROM conversations c
                ORDER BY c.updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
            return dict(row) if row else None

    def create_conversation(
        self, title: str = "New Chat", collection_id: Optional[str] = None
    ) -> Dict[str, Any]:
        cid = generate_id("conv")
        now = utc_now_iso()
        with db_session(self.db_path) as conn:
            conn.execute(
                "INSERT INTO conversations (id, title, collection_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (cid, title.strip() or "New Chat", collection_id, now, now),
            )
        return {
            "id": cid,
            "title": title.strip() or "New Chat",
            "collection_id": collection_id,
            "created_at": now,
            "updated_at": now,
            "message_count": 0,
        }

    def rename_conversation(self, conversation_id: str, title: str) -> Optional[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            conn.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title.strip(), utc_now_iso(), conversation_id),
            )
        return self.get_conversation(conversation_id)

    def delete_conversation(self, conversation_id: str) -> bool:
        with db_session(self.db_path) as conn:
            cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
            return cur.rowcount > 0

    def clear_messages(self, conversation_id: str) -> None:
        with db_session(self.db_path) as conn:
            conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (utc_now_iso(), conversation_id),
            )

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        sources: Optional[List[Dict[str, Any]]] = None,
        answer_style: str = "detailed",
        strict_mode: bool = True,
    ) -> Dict[str, Any]:
        mid = generate_id("msg")
        now = utc_now_iso()
        sources_json = json.dumps(sources or [])
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO messages (
                    id, conversation_id, role, content, sources_json, answer_style, strict_mode, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (mid, conversation_id, role, content, sources_json, answer_style, 1 if strict_mode else 0, now),
            )
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
        return {
            "id": mid,
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "sources": sources or [],
            "answer_style": answer_style,
            "strict_mode": strict_mode,
            "created_at": now,
        }

    def get_messages(self, conversation_id: str) -> List[Dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
                (conversation_id,),
            ).fetchall()
            result = []
            for r in rows:
                item = dict(r)
                try:
                    item["sources"] = json.loads(item.pop("sources_json", "[]") or "[]")
                except json.JSONDecodeError:
                    item["sources"] = []
                item["strict_mode"] = bool(item.get("strict_mode", 1))
                result.append(item)
            return result
