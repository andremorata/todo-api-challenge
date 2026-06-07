from typing import Any, Optional

from app.models.bulk import BulkUpdateItem
from app.models.tasks import Task, TaskCreate, TaskStatus, TaskUpdate
from app.repository.attachments import AttachmentRepository
from app.repository.tags import TagRepository
from app.repository.tasks import TaskRepository
from app.services.attachments import AttachmentStore
from app.services.exceptions import ConflictError, NotFoundError


class TaskService:
    """Business rules for tasks. Talks Pydantic in, Pydantic out; persists via TaskRepository."""

    def __init__(
        self,
        repo: TaskRepository,
        tag_repo: TagRepository,
        attachment_repo: AttachmentRepository,
        attachment_store: AttachmentStore,
    ):
        self.repo = repo
        self.tag_repo = tag_repo
        self.attachment_repo = attachment_repo
        self.attachment_store = attachment_store

    def _with_tags(self, row: dict[str, Any]) -> dict[str, Any]:
        row["tags"] = self.tag_repo.list_for_task(row["id"])
        row["attachments"] = self.attachment_repo.list_for_task(row["id"])
        return row

    def create(self, payload: TaskCreate) -> Task:
        if payload.parent_id is not None and self.repo.find_by_id(payload.parent_id) is None:
            raise NotFoundError(f"Parent task {payload.parent_id} not found")
        row = self.repo.insert(payload.model_dump(mode="json"))
        return Task.model_validate(self._with_tags(row))

    def get(self, task_id: int) -> Task:
        row = self.repo.find_by_id(task_id)
        if row is None:
            raise NotFoundError(f"Task {task_id} not found")
        return Task.model_validate(self._with_tags(row))

    def list_tasks(
        self,
        *,
        status: Optional[str] = None,
        priority: Optional[int] = None,
        tag: Optional[str] = None,
        overdue: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> list[Task]:
        rows = self.repo.list_filtered(
            status=status,
            priority=priority,
            tag=tag,
            overdue=overdue,
            search=search,
        )
        return [Task.model_validate(self._with_tags(r)) for r in rows]

    def update(self, task_id: int, payload: TaskUpdate) -> Task:
        if self.repo.find_by_id(task_id) is None:
            raise NotFoundError(f"Task {task_id} not found")
        row = self.repo.update(task_id, payload.model_dump(mode="json", exclude_unset=True))
        return Task.model_validate(self._with_tags(row))

    def delete(self, task_id: int) -> None:
        if self.repo.find_by_id(task_id) is None:
            raise NotFoundError(f"Task {task_id} not found")
        for attachment in self.attachment_repo.list_for_task(task_id):
            self.attachment_store.delete(attachment["stored_path"])
        self.repo.delete(task_id)

    def bulk_update(self, items: list[BulkUpdateItem]) -> list[Task]:
        """Apply every update atomically: all of them commit, or none does."""
        updated_rows: list[dict[str, Any]] = []
        try:
            for idx, item in enumerate(items):
                fields_data = item.fields.model_dump(mode="json", exclude_unset=True)
                row = self.repo.apply_update(item.id, fields_data)
                if row is None:
                    raise NotFoundError(f"item {idx}: task {item.id} not found")
                updated_rows.append(row)
        except Exception:
            self.repo.rollback()
            raise
        self.repo.commit()
        return [Task.model_validate(self._with_tags(r)) for r in updated_rows]

    def complete(self, task_id: int) -> Task:
        if self.repo.find_by_id(task_id) is None:
            raise NotFoundError(f"Task {task_id} not found")
        pending = [
            sub
            for sub in self.repo.list_subtasks(task_id)
            if sub["status"] != TaskStatus.DONE.value
        ]
        if pending:
            raise ConflictError(
                f"Task {task_id} has {len(pending)} pending subtask(s)"
            )
        row = self.repo.update(task_id, {"status": TaskStatus.DONE.value})
        return Task.model_validate(self._with_tags(row))
