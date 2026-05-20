import sqlite3
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.auth import require_api_key
from app.config import get_settings
from app.db import get_db
from app.models.attachments import AttachmentMeta
from app.repository.attachments import AttachmentRepository
from app.repository.tasks import TaskRepository
from app.services.attachments import AttachmentService, AttachmentStore
from app.services.exceptions import (
    NotFoundError,
    PayloadTooLargeError,
    UnsupportedMediaTypeError,
)

router = APIRouter(
    tags=["attachments"],
    dependencies=[Depends(require_api_key)],
)


def get_attachment_service(conn: sqlite3.Connection = Depends(get_db)) -> AttachmentService:
    settings = get_settings()
    store = AttachmentStore(Path(settings.upload_dir))
    return AttachmentService(
        AttachmentRepository(conn),
        TaskRepository(conn),
        store,
        settings.max_upload_bytes,
    )


@router.post(
    "/tasks/{task_id}/attachments",
    response_model=AttachmentMeta,
    status_code=status.HTTP_201_CREATED,
)
def upload_attachment(
    task_id: int,
    file: UploadFile = File(...),
    service: AttachmentService = Depends(get_attachment_service),
) -> AttachmentMeta:
    try:
        return service.add(task_id, file.file, file.filename, file.content_type)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except UnsupportedMediaTypeError as exc:
        raise HTTPException(status_code=415, detail=str(exc))
    except PayloadTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc))


@router.get("/attachments/{attachment_id}/download")
def download_attachment(
    attachment_id: int,
    service: AttachmentService = Depends(get_attachment_service),
):
    try:
        row = service.get(attachment_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    path = service.store.absolute_path(row["stored_path"])
    return FileResponse(
        path=str(path),
        media_type=row["content_type"],
        filename=row["filename"],
    )


@router.delete("/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attachment(
    attachment_id: int,
    service: AttachmentService = Depends(get_attachment_service),
) -> None:
    try:
        service.remove(attachment_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
