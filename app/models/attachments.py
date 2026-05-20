from datetime import datetime

from pydantic import BaseModel


class AttachmentMeta(BaseModel):
    id: int
    task_id: int
    filename: str
    size: int
    content_type: str
    created_at: datetime
