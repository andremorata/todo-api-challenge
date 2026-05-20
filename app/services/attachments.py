import uuid
from pathlib import Path
from typing import BinaryIO

from app.models.attachments import AttachmentMeta
from app.repository.attachments import AttachmentRepository
from app.repository.tasks import TaskRepository
from app.services.exceptions import (
    NotFoundError,
    PayloadTooLargeError,
    UnsupportedMediaTypeError,
)

ALLOWED_CONTENT_TYPES: frozenset[str] = frozenset(
    {
        "application/pdf",
        "application/zip",
        "text/plain",
        "text/markdown",
        "text/csv",
    }
)
ALLOWED_PREFIXES: tuple[str, ...] = ("image/",)
SAFE_EXTENSION_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789."


def _is_allowed(content_type: str) -> bool:
    if content_type in ALLOWED_CONTENT_TYPES:
        return True
    return any(content_type.startswith(prefix) for prefix in ALLOWED_PREFIXES)


def _sanitised_extension(filename: str | None) -> str:
    if not filename:
        return ""
    suffix = Path(filename).suffix.lower()
    safe = "".join(c for c in suffix if c in SAFE_EXTENSION_CHARS)
    return safe[:16]


class AttachmentStore:
    """Deep module wrapping filesystem operations for attachments.

    The store generates the storage name (UUID + sanitised extension) and refuses to
    resolve any path that would escape the configured upload directory. Callers must
    not pass externally-supplied paths to ``read_bytes`` / ``delete`` — they always
    work with values previously produced by ``save``.
    """

    def __init__(self, upload_dir: Path):
        self.upload_dir = Path(upload_dir).resolve()
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def _resolve(self, stored_path: str) -> Path:
        candidate = (self.upload_dir / stored_path).resolve()
        if not candidate.is_relative_to(self.upload_dir):
            raise ValueError("path escapes upload directory")
        return candidate

    def save(self, source: BinaryIO, filename: str | None, max_bytes: int) -> tuple[str, int]:
        stored_name = f"{uuid.uuid4().hex}{_sanitised_extension(filename)}"
        target = self._resolve(stored_name)
        written = 0
        with target.open("wb") as out:
            while True:
                chunk = source.read(64 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    out.close()
                    target.unlink(missing_ok=True)
                    raise PayloadTooLargeError(
                        f"upload exceeds {max_bytes} bytes"
                    )
                out.write(chunk)
        return stored_name, written

    def read_bytes(self, stored_path: str) -> bytes:
        return self._resolve(stored_path).read_bytes()

    def absolute_path(self, stored_path: str) -> Path:
        return self._resolve(stored_path)

    def delete(self, stored_path: str) -> None:
        try:
            self._resolve(stored_path).unlink(missing_ok=True)
        except ValueError:
            # Refuse silently on path-escape attempts during cleanup.
            return


class AttachmentService:
    def __init__(
        self,
        repo: AttachmentRepository,
        task_repo: TaskRepository,
        store: AttachmentStore,
        max_bytes: int,
    ):
        self.repo = repo
        self.task_repo = task_repo
        self.store = store
        self.max_bytes = max_bytes

    def add(
        self,
        task_id: int,
        source: BinaryIO,
        filename: str | None,
        content_type: str | None,
    ) -> AttachmentMeta:
        if self.task_repo.find_by_id(task_id) is None:
            raise NotFoundError(f"Task {task_id} not found")
        ct = content_type or "application/octet-stream"
        if not _is_allowed(ct):
            raise UnsupportedMediaTypeError(f"content type '{ct}' is not allowed")

        stored_name, size = self.store.save(source, filename, self.max_bytes)
        row = self.repo.insert(
            task_id=task_id,
            filename=filename or stored_name,
            stored_path=stored_name,
            size=size,
            content_type=ct,
        )
        return AttachmentMeta.model_validate(row)

    def get(self, attachment_id: int) -> dict:
        row = self.repo.find_by_id(attachment_id)
        if row is None:
            raise NotFoundError(f"Attachment {attachment_id} not found")
        return row

    def remove(self, attachment_id: int) -> None:
        row = self.repo.find_by_id(attachment_id)
        if row is None:
            raise NotFoundError(f"Attachment {attachment_id} not found")
        self.repo.delete(attachment_id)
        self.store.delete(row["stored_path"])

    def remove_for_task(self, task_id: int) -> None:
        for row in self.repo.list_for_task(task_id):
            self.store.delete(row["stored_path"])
