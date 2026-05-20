import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AttachmentRepository:
    """Raw-SQL data access for attachment metadata."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def insert(
        self,
        task_id: int,
        filename: str,
        stored_path: str,
        size: int,
        content_type: str,
    ) -> dict[str, Any]:
        now = _now_iso()
        cur = self.conn.execute(
            """
            INSERT INTO attachments (task_id, filename, stored_path, size, content_type, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (task_id, filename, stored_path, size, content_type, now),
        )
        self.conn.commit()
        return self.find_by_id(cur.lastrowid)  # type: ignore[arg-type]

    def find_by_id(self, attachment_id: int) -> Optional[dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM attachments WHERE id = ?", (attachment_id,))
        row = cur.fetchone()
        return dict(row) if row else None

    def list_for_task(self, task_id: int) -> list[dict[str, Any]]:
        cur = self.conn.execute(
            "SELECT * FROM attachments WHERE task_id = ? ORDER BY id",
            (task_id,),
        )
        return [dict(r) for r in cur.fetchall()]

    def delete(self, attachment_id: int) -> bool:
        cur = self.conn.execute("DELETE FROM attachments WHERE id = ?", (attachment_id,))
        self.conn.commit()
        return cur.rowcount > 0
