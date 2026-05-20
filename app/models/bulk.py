from pydantic import BaseModel

from app.models.tasks import TaskUpdate


class BulkUpdateItem(BaseModel):
    id: int
    fields: TaskUpdate


class BulkUpdateRequest(BaseModel):
    updates: list[BulkUpdateItem]
