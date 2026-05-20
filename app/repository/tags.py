import sqlite3
from typing import Any, Optional


class TagRepository:
    """Raw-SQL data access for tags and their associations with tasks."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def find_by_id(self, tag_id: int) -> Optional[dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM tags WHERE id = ?", (tag_id,))
        row = cur.fetchone()
        return dict(row) if row else None

    def find_by_name(self, name: str) -> Optional[dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM tags WHERE name = ?", (name,))
        row = cur.fetchone()
        return dict(row) if row else None

    def list_all(self) -> list[dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM tags ORDER BY name")
        return [dict(r) for r in cur.fetchall()]

    def insert(self, name: str) -> dict[str, Any]:
        cur = self.conn.execute("INSERT INTO tags (name) VALUES (?)", (name,))
        self.conn.commit()
        return {"id": cur.lastrowid, "name": name}

    def delete(self, tag_id: int) -> bool:
        cur = self.conn.execute("DELETE FROM tags WHERE id = ?", (tag_id,))
        self.conn.commit()
        return cur.rowcount > 0

    def attach(self, task_id: int, tag_id: int) -> None:
        self.conn.execute(
            "INSERT OR IGNORE INTO task_tags (task_id, tag_id) VALUES (?, ?)",
            (task_id, tag_id),
        )
        self.conn.commit()

    def detach(self, task_id: int, tag_id: int) -> bool:
        cur = self.conn.execute(
            "DELETE FROM task_tags WHERE task_id = ? AND tag_id = ?",
            (task_id, tag_id),
        )
        self.conn.commit()
        return cur.rowcount > 0

    def list_for_task(self, task_id: int) -> list[dict[str, Any]]:
        cur = self.conn.execute(
            """
            SELECT g.id, g.name
            FROM tags g
            JOIN task_tags tt ON tt.tag_id = g.id
            WHERE tt.task_id = ?
            ORDER BY g.name
            """,
            (task_id,),
        )
        return [dict(r) for r in cur.fetchall()]
