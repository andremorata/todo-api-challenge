import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_dict(row: sqlite3.Row | None) -> Optional[dict[str, Any]]:
    return dict(row) if row is not None else None


def _escape_like(term: str) -> str:
    """Escape LIKE wildcards so the term is matched as a literal substring."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class TaskRepository:
    """Raw-SQL data access for tasks. Knows nothing about HTTP or business rules."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def find_by_id(self, task_id: int) -> Optional[dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        return _row_to_dict(cur.fetchone())

    def list_all(self) -> list[dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM tasks ORDER BY id")
        return [dict(r) for r in cur.fetchall()]

    def list_filtered(
        self,
        *,
        status: Optional[str] = None,
        priority: Optional[int] = None,
        tag: Optional[str] = None,
        overdue: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        sql = "SELECT DISTINCT t.* FROM tasks t"
        joins: list[str] = []
        where: list[str] = []
        params: list[Any] = []

        if tag is not None:
            joins.append("INNER JOIN task_tags tt ON tt.task_id = t.id")
            joins.append("INNER JOIN tags g ON g.id = tt.tag_id")
            where.append("g.name = ?")
            params.append(tag)

        if status is not None:
            where.append("t.status = ?")
            params.append(status)

        if priority is not None:
            where.append("t.priority = ?")
            params.append(priority)

        if overdue:
            where.append("t.due_date IS NOT NULL AND t.due_date < ? AND t.status != 'done'")
            params.append(_now_iso())

        if search:
            like = f"%{_escape_like(search)}%"
            where.append(
                "(t.title LIKE ? ESCAPE '\\' "
                "OR COALESCE(t.description, '') LIKE ? ESCAPE '\\')"
            )
            params.append(like)
            params.append(like)

        if joins:
            sql += " " + " ".join(joins)
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY t.id"

        cur = self.conn.execute(sql, tuple(params))
        return [dict(r) for r in cur.fetchall()]

    def insert(self, data: dict[str, Any]) -> dict[str, Any]:
        now = _now_iso()
        cur = self.conn.execute(
            """
            INSERT INTO tasks (title, description, status, priority, due_date, parent_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["title"],
                data.get("description"),
                data.get("status", "todo"),
                data.get("priority", 3),
                data.get("due_date"),
                data.get("parent_id"),
                now,
                now,
            ),
        )
        self.conn.commit()
        return self.find_by_id(cur.lastrowid)  # type: ignore[arg-type]

    def update(self, task_id: int, data: dict[str, Any]) -> Optional[dict[str, Any]]:
        row = self.apply_update(task_id, data)
        if row is None:
            return None
        self.conn.commit()
        return row

    def apply_update(self, task_id: int, data: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Issue an UPDATE without committing. The caller controls the transaction."""
        existing = self.find_by_id(task_id)
        if existing is None:
            return None
        if not data:
            return existing

        fields: list[str] = []
        values: list[Any] = []
        for key in ("title", "description", "status", "priority", "due_date", "parent_id"):
            if key in data:
                fields.append(f"{key} = ?")
                values.append(data[key])

        if not fields:
            return existing

        fields.append("updated_at = ?")
        values.append(_now_iso())
        values.append(task_id)

        sql = f"UPDATE tasks SET {', '.join(fields)} WHERE id = ?"
        cur = self.conn.execute(sql, tuple(values))
        if cur.rowcount == 0:
            return None
        return self.find_by_id(task_id)

    def delete(self, task_id: int) -> bool:
        cur = self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()
        return cur.rowcount > 0

    def list_subtasks(self, parent_id: int) -> list[dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM tasks WHERE parent_id = ?", (parent_id,))
        return [dict(r) for r in cur.fetchall()]

    def commit(self) -> None:
        self.conn.commit()

    def rollback(self) -> None:
        self.conn.rollback()
