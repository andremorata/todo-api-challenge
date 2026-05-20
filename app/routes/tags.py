import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import require_api_key
from app.db import get_db
from app.models.tags import Tag, TagCreate
from app.repository.tags import TagRepository
from app.repository.tasks import TaskRepository
from app.services.exceptions import ConflictError, NotFoundError
from app.services.tags import TagService

router = APIRouter(
    tags=["tags"],
    dependencies=[Depends(require_api_key)],
)


def get_tag_service(conn: sqlite3.Connection = Depends(get_db)) -> TagService:
    return TagService(TagRepository(conn), TaskRepository(conn))


@router.post("/tags", response_model=Tag, status_code=status.HTTP_201_CREATED)
def create_tag(payload: TagCreate, service: TagService = Depends(get_tag_service)) -> Tag:
    try:
        return service.create(payload)
    except ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("/tags", response_model=list[Tag])
def list_tags(service: TagService = Depends(get_tag_service)) -> list[Tag]:
    return service.list_all()


@router.delete("/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tag(tag_id: int, service: TagService = Depends(get_tag_service)) -> None:
    try:
        service.delete(tag_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/tasks/{task_id}/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def attach_tag(
    task_id: int,
    tag_id: int,
    service: TagService = Depends(get_tag_service),
) -> None:
    try:
        service.attach(task_id, tag_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/tasks/{task_id}/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def detach_tag(
    task_id: int,
    tag_id: int,
    service: TagService = Depends(get_tag_service),
) -> None:
    try:
        service.detach(task_id, tag_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
