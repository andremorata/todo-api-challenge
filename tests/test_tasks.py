from datetime import datetime, timedelta, timezone


def _future_iso(hours: int = 24) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()


def test_create_task_returns_201_with_full_payload(client, auth_headers):
    payload = {
        "title": "Write PRD",
        "description": "Draft the v1 PRD",
        "priority": 2,
        "due_date": _future_iso(),
    }
    response = client.post("/tasks", json=payload, headers=auth_headers)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["title"] == "Write PRD"
    assert body["status"] == "todo"
    assert body["priority"] == 2
    assert body["created_at"] is not None


def test_create_requires_api_key(client):
    response = client.post("/tasks", json={"title": "noauth"})
    assert response.status_code == 401


def test_create_rejects_invalid_priority(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": "bad", "priority": 99},
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_create_rejects_past_due_date(client, auth_headers):
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    response = client.post(
        "/tasks",
        json={"title": "bad", "due_date": past},
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_create_with_unknown_parent_returns_404(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": "orphan", "parent_id": 999},
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_list_returns_all_tasks(client, auth_headers):
    for title in ("a", "b", "c"):
        client.post("/tasks", json={"title": title}, headers=auth_headers)
    response = client.get("/tasks", headers=auth_headers)
    assert response.status_code == 200
    assert [t["title"] for t in response.json()] == ["a", "b", "c"]


def test_get_existing_task(client, auth_headers):
    created = client.post("/tasks", json={"title": "x"}, headers=auth_headers).json()
    response = client.get(f"/tasks/{created['id']}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_unknown_task_returns_404(client, auth_headers):
    response = client.get("/tasks/9999", headers=auth_headers)
    assert response.status_code == 404


def test_patch_updates_fields(client, auth_headers):
    created = client.post("/tasks", json={"title": "old"}, headers=auth_headers).json()
    response = client.patch(
        f"/tasks/{created['id']}",
        json={"title": "new", "priority": 5},
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "new"
    assert body["priority"] == 5


def test_patch_unknown_task_returns_404(client, auth_headers):
    response = client.patch("/tasks/9999", json={"title": "x"}, headers=auth_headers)
    assert response.status_code == 404


def test_delete_existing_task_returns_204(client, auth_headers):
    created = client.post("/tasks", json={"title": "x"}, headers=auth_headers).json()
    response = client.delete(f"/tasks/{created['id']}", headers=auth_headers)
    assert response.status_code == 204
    # ensure it's actually gone
    follow_up = client.get(f"/tasks/{created['id']}", headers=auth_headers)
    assert follow_up.status_code == 404


def test_delete_unknown_task_returns_404(client, auth_headers):
    response = client.delete("/tasks/9999", headers=auth_headers)
    assert response.status_code == 404
