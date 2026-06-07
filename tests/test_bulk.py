def _create(client, auth_headers, title, priority=3):
    return client.post(
        "/tasks",
        json={"title": title, "priority": priority},
        headers=auth_headers,
    ).json()


def test_bulk_update_applies_all_valid_changes(client, auth_headers):
    t1 = _create(client, auth_headers, "a", priority=3)
    t2 = _create(client, auth_headers, "b", priority=3)
    t3 = _create(client, auth_headers, "c", priority=3)

    payload = {
        "updates": [
            {"id": t1["id"], "fields": {"priority": 1}},
            {"id": t2["id"], "fields": {"priority": 4, "status": "in_progress"}},
            {"id": t3["id"], "fields": {"title": "renamed"}},
        ]
    }
    response = client.patch("/tasks/bulk", json=payload, headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 3

    persisted = {t["id"]: t for t in client.get("/tasks", headers=auth_headers).json()}
    assert persisted[t1["id"]]["priority"] == 1
    assert persisted[t2["id"]]["priority"] == 4
    assert persisted[t2["id"]]["status"] == "in_progress"
    assert persisted[t3["id"]]["title"] == "renamed"


def test_bulk_update_rejects_invalid_priority_with_422(client, auth_headers):
    t1 = _create(client, auth_headers, "a")
    payload = {"updates": [{"id": t1["id"], "fields": {"priority": 99}}]}
    response = client.patch("/tasks/bulk", json=payload, headers=auth_headers)
    assert response.status_code == 422


def test_bulk_update_requires_api_key(client):
    response = client.patch("/tasks/bulk", json={"updates": []})
    assert response.status_code == 401


def test_bulk_update_empty_list_returns_empty(client, auth_headers):
    response = client.patch("/tasks/bulk", json={"updates": []}, headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []


def test_bulk_update_rolls_back_on_unknown_id(client, auth_headers):
    t1 = _create(client, auth_headers, "first", priority=3)
    t3 = _create(client, auth_headers, "last", priority=3)

    payload = {
        "updates": [
            {"id": t1["id"], "fields": {"priority": 1}},
            {"id": 999999, "fields": {"priority": 5}},
            {"id": t3["id"], "fields": {"title": "renamed"}},
        ]
    }
    response = client.patch("/tasks/bulk", json=payload, headers=auth_headers)
    assert response.status_code == 400

    persisted = {t["id"]: t for t in client.get("/tasks", headers=auth_headers).json()}
    assert persisted[t1["id"]]["priority"] == 3
    assert persisted[t3["id"]]["title"] == "last"
