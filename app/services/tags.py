from app.models.tags import Tag, TagCreate
from app.repository.tags import TagRepository
from app.repository.tasks import TaskRepository
from app.services.exceptions import ConflictError, NotFoundError


class TagService:
    def __init__(self, tag_repo: TagRepository, task_repo: TaskRepository):
        self.tag_repo = tag_repo
        self.task_repo = task_repo

    def create(self, payload: TagCreate) -> Tag:
        if self.tag_repo.find_by_name(payload.name) is not None:
            raise ConflictError(f"Tag '{payload.name}' already exists")
        row = self.tag_repo.insert(payload.name)
        return Tag.model_validate(row)

    def list_all(self) -> list[Tag]:
        return [Tag.model_validate(r) for r in self.tag_repo.list_all()]

    def delete(self, tag_id: int) -> None:
        if self.tag_repo.find_by_id(tag_id) is None:
            raise NotFoundError(f"Tag {tag_id} not found")
        self.tag_repo.delete(tag_id)

    def attach(self, task_id: int, tag_id: int) -> None:
        if self.task_repo.find_by_id(task_id) is None:
            raise NotFoundError(f"Task {task_id} not found")
        if self.tag_repo.find_by_id(tag_id) is None:
            raise NotFoundError(f"Tag {tag_id} not found")
        self.tag_repo.attach(task_id, tag_id)

    def detach(self, task_id: int, tag_id: int) -> None:
        if self.task_repo.find_by_id(task_id) is None:
            raise NotFoundError(f"Task {task_id} not found")
        if not self.tag_repo.detach(task_id, tag_id):
            raise NotFoundError(f"Tag {tag_id} is not attached to task {task_id}")
