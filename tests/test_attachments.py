import io
from pathlib import Path

import pytest

from app.services.attachments import AttachmentStore


def _make_task(client, auth_headers):
    return client.post("/tasks", json={"title": "with-attachment"}, headers=auth_headers).json()


def test_upload_and_download_attachment(client, auth_headers):
    task = _make_task(client, auth_headers)
    files = {"file": ("notes.txt", b"hello world", "text/plain")}
    response = client.post(f"/tasks/{task['id']}/attachments", files=files, headers=auth_headers)
    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "notes.txt"
    assert body["size"] == len(b"hello world")
    assert body["content_type"] == "text/plain"

    download = client.get(f"/attachments/{body['id']}/download", headers=auth_headers)
    assert download.status_code == 200
    assert download.content == b"hello world"


def test_upload_oversized_returns_413(client, auth_headers, monkeypatch):
    monkeypatch.setenv("MAX_UPLOAD_BYTES", "10")
    from app.config import get_settings
    get_settings.cache_clear()

    task = _make_task(client, auth_headers)
    files = {"file": ("big.txt", b"x" * 100, "text/plain")}
    response = client.post(f"/tasks/{task['id']}/attachments", files=files, headers=auth_headers)
    assert response.status_code == 413


def test_upload_rejects_unsupported_type(client, auth_headers):
    task = _make_task(client, auth_headers)
    files = {"file": ("a.exe", b"MZ", "application/x-msdownload")}
    response = client.post(f"/tasks/{task['id']}/attachments", files=files, headers=auth_headers)
    assert response.status_code == 415


def test_upload_to_unknown_task_returns_404(client, auth_headers):
    files = {"file": ("n.txt", b"x", "text/plain")}
    response = client.post("/tasks/9999/attachments", files=files, headers=auth_headers)
    assert response.status_code == 404


def test_delete_attachment(client, auth_headers):
    task = _make_task(client, auth_headers)
    files = {"file": ("n.txt", b"x", "text/plain")}
    created = client.post(
        f"/tasks/{task['id']}/attachments", files=files, headers=auth_headers
    ).json()

    response = client.delete(f"/attachments/{created['id']}", headers=auth_headers)
    assert response.status_code == 204

    follow_up = client.get(f"/attachments/{created['id']}/download", headers=auth_headers)
    assert follow_up.status_code == 404


def test_deleting_task_removes_attachments(client, auth_headers):
    task = _make_task(client, auth_headers)
    files = {"file": ("n.txt", b"data", "text/plain")}
    created = client.post(
        f"/tasks/{task['id']}/attachments", files=files, headers=auth_headers
    ).json()

    r = client.delete(f"/tasks/{task['id']}", headers=auth_headers)
    assert r.status_code == 204

    follow = client.get(f"/attachments/{created['id']}/download", headers=auth_headers)
    assert follow.status_code == 404


def test_task_response_includes_attachments(client, auth_headers):
    task = _make_task(client, auth_headers)
    files = {"file": ("n.txt", b"x", "text/plain")}
    client.post(f"/tasks/{task['id']}/attachments", files=files, headers=auth_headers)
    fetched = client.get(f"/tasks/{task['id']}", headers=auth_headers).json()
    assert len(fetched["attachments"]) == 1
    assert fetched["attachments"][0]["filename"] == "n.txt"


def test_attachment_store_blocks_path_traversal(tmp_path):
    store = AttachmentStore(tmp_path)
    with pytest.raises(ValueError):
        store.absolute_path("../escape.txt")
    with pytest.raises(ValueError):
        store.absolute_path("../../etc/passwd")


def test_attachment_store_save_writes_inside_upload_dir(tmp_path):
    store = AttachmentStore(tmp_path)
    name, size = store.save(io.BytesIO(b"abc"), "file.txt", max_bytes=10)
    target = tmp_path / name
    assert target.exists()
    assert target.read_bytes() == b"abc"
    assert size == 3
    # stored name has uuid hex + .txt extension
    assert name.endswith(".txt")
    assert len(Path(name).stem) == 32
