from pydantic import BaseModel


class TopTag(BaseModel):
    name: str
    task_count: int


class Stats(BaseModel):
    total: int
    status_counts: dict[str, int]
    priority_counts: dict[int, int]
    overdue_count: int
    completion_rate: float
    top_tags: list[TopTag]
