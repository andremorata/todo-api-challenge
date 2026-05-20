import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth import require_api_key
from app.config import get_settings
from app.db import get_db
from app.models.bulk import BulkUpdateRequest
from app.models.tasks import Task, TaskCreate, TaskUpdate
from app.repository.attachments import AttachmentRepository
from app.repository.tags import TagRepository
from app.repository.tasks import TaskRepository
from app.services.attachments import AttachmentStore
from app.services.exceptions import ConflictError, NotFoundError
from app.services.tasks import TaskService

router = APIRouter(
    prefix="/tasks",
    tags=["tasks"],
    dependencies=[Depends(require_api_key)],
)


def get_task_service(conn: sqlite3.Connection = Depends(get_db)) -> TaskService:
    settings = get_settings()
    return TaskService(
        TaskRepository(conn),
        TagRepository(conn),
        AttachmentRepository(conn),
        AttachmentStore(Path(settings.upload_dir)),
    )


@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, service: TaskService = Depends(get_task_service)) -> Task:
    try:
        return service.create(payload)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("", response_model=list[Task])
def list_tasks(
    service: TaskService = Depends(get_task_service),
    status: Optional[str] = Query(default=None, description="Filter by status (todo/in_progress/done)"),
    priority: Optional[int] = Query(default=None, ge=1, le=5),
    tag: Optional[str] = Query(default=None, description="Filter by tag name"),
    overdue: Optional[bool] = Query(default=None, description="Return only overdue and unfinished tasks"),
    search: Optional[str] = Query(default=None, description="Match in title and description"),
) -> list[Task]:
    return service.list_tasks(
        status=status,
        priority=priority,
        tag=tag,
        overdue=overdue,
        search=search,
    )


@router.get("/{task_id}", response_model=Task)
def get_task(task_id: int, service: TaskService = Depends(get_task_service)) -> Task:
    try:
        return service.get(task_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch("/bulk", response_model=list[Task])
def bulk_update(
    payload: BulkUpdateRequest,
    service: TaskService = Depends(get_task_service),
) -> list[Task]:
    try:
        return service.bulk_update(payload.updates)
    except NotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.patch("/{task_id}", response_model=Task)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    service: TaskService = Depends(get_task_service),
) -> Task:
    try:
        return service.update(task_id, payload)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, service: TaskService = Depends(get_task_service)) -> None:
    try:
        service.delete(task_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{task_id}/complete", response_model=Task)
def complete_task(task_id: int, service: TaskService = Depends(get_task_service)) -> Task:
    try:
        return service.complete(task_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
