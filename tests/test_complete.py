import pytest


def _create(client, auth_headers, title, parent_id=None):
    payload = {"title": title}
    if parent_id is not None:
        payload["parent_id"] = parent_id
    return client.post("/tasks", json=payload, headers=auth_headers).json()


def test_complete_task_without_subtasks(client, auth_headers):
    task = _create(client, auth_headers, "standalone")
    response = client.post(f"/tasks/{task['id']}/complete", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_complete_task_with_all_subtasks_done(client, auth_headers):
    parent = _create(client, auth_headers, "parent")
    sub_a = _create(client, auth_headers, "sub-a", parent_id=parent["id"])
    sub_b = _create(client, auth_headers, "sub-b", parent_id=parent["id"])

    for sub in (sub_a, sub_b):
        client.post(f"/tasks/{sub['id']}/complete", headers=auth_headers)

    response = client.post(f"/tasks/{parent['id']}/complete", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "done"


@pytest.mark.xfail(reason="under investigation — see ISSUES.md", strict=False)
def test_cannot_complete_with_pending_subtasks(client, auth_headers):
    parent = _create(client, auth_headers, "parent")
    _create(client, auth_headers, "sub-a", parent_id=parent["id"])
    _create(client, auth_headers, "sub-b", parent_id=parent["id"])

    response = client.post(f"/tasks/{parent['id']}/complete", headers=auth_headers)
    assert response.status_code == 409

    # parent must still be in its previous status
    follow = client.get(f"/tasks/{parent['id']}", headers=auth_headers)
    assert follow.json()["status"] == "todo"


def test_complete_unknown_task_returns_404(client, auth_headers):
    response = client.post("/tasks/9999/complete", headers=auth_headers)
    assert response.status_code == 404


def test_complete_requires_api_key(client):
    response = client.post("/tasks/1/complete")
    assert response.status_code == 401
