import sqlite3
from datetime import datetime, timezone

from app.models.stats import Stats, TopTag


class StatsService:
    """Computes aggregate statistics about the task collection.

    The interface is a single ``compute()`` call returning a Stats object. All
    aggregates run via SQL — no row materialisation in Python.
    """

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def compute(self) -> Stats:
        now = datetime.now(timezone.utc).isoformat()

        total = self.conn.execute("SELECT COUNT(*) AS n FROM tasks").fetchone()["n"]

        status_counts = {
            row["status"]: row["n"]
            for row in self.conn.execute(
                "SELECT status, COUNT(*) AS n FROM tasks GROUP BY status"
            )
        }
        priority_counts = {
            int(row["priority"]): row["n"]
            for row in self.conn.execute(
                "SELECT priority, COUNT(*) AS n FROM tasks GROUP BY priority"
            )
        }
        overdue_count = self.conn.execute(
            """
            SELECT COUNT(*) AS n FROM tasks
            WHERE due_date IS NOT NULL AND due_date < ? AND status != 'done'
            """,
            (now,),
        ).fetchone()["n"]

        done = status_counts.get("done", 0)
        completion_rate = (done / total) if total else 0.0

        top_tags = [
            TopTag(name=row["name"], task_count=row["n"])
            for row in self.conn.execute(
                """
                SELECT g.name, COUNT(tt.task_id) AS n
                FROM tags g
                JOIN task_tags tt ON tt.tag_id = g.id
                GROUP BY g.id, g.name
                ORDER BY n DESC, g.name
                LIMIT 5
                """
            )
        ]

        return Stats(
            total=total,
            status_counts=status_counts,
            priority_counts=priority_counts,
            overdue_count=overdue_count,
            completion_rate=completion_rate,
            top_tags=top_tags,
        )
