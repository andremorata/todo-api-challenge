from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.attachments import AttachmentMeta
from app.models.tags import Tag


class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


def _ensure_future(value: Optional[datetime]) -> Optional[datetime]:
    if value is None:
        return value
    now = datetime.now(timezone.utc)
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    if value < now:
        raise ValueError("due_date must be in the future")
    return value


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: TaskStatus = TaskStatus.TODO
    priority: int = Field(default=3, ge=1, le=5)
    due_date: Optional[datetime] = None
    parent_id: Optional[int] = None

    _validate_due_date = field_validator("due_date")(lambda cls, v: _ensure_future(v))


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[TaskStatus] = None
    priority: Optional[int] = Field(default=None, ge=1, le=5)
    due_date: Optional[datetime] = None
    parent_id: Optional[int] = None


class Task(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str] = None
    status: TaskStatus
    priority: int
    due_date: Optional[datetime] = None
    parent_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    tags: list[Tag] = []
    attachments: list[AttachmentMeta] = []
