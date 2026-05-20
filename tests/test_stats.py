from datetime import datetime, timedelta, timezone


def _create(client, auth_headers, **fields):
    payload = {"title": fields.pop("title", "x"), **fields}
    return client.post("/tasks", json=payload, headers=auth_headers).json()


def test_stats_on_empty_db(client, auth_headers):
    response = client.get("/stats", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["status_counts"] == {}
    assert body["priority_counts"] == {}
    assert body["overdue_count"] == 0
    assert body["completion_rate"] == 0.0
    assert body["top_tags"] == []


def test_stats_counts_status_and_priority(client, auth_headers):
    t1 = _create(client, auth_headers, title="a", priority=1)
    t2 = _create(client, auth_headers, title="b", priority=5)
    t3 = _create(client, auth_headers, title="c", priority=5)
    client.patch(f"/tasks/{t1['id']}", json={"status": "done"}, headers=auth_headers)
    client.patch(f"/tasks/{t2['id']}", json={"status": "in_progress"}, headers=auth_headers)

    body = client.get("/stats", headers=auth_headers).json()
    assert body["total"] == 3
    assert body["status_counts"] == {"todo": 1, "in_progress": 1, "done": 1}
    assert body["priority_counts"] == {"1": 1, "5": 2}
    assert abs(body["completion_rate"] - 1 / 3) < 1e-9


def test_stats_top_tags(client, auth_headers):
    t1 = _create(client, auth_headers, title="x")
    t2 = _create(client, auth_headers, title="y")
    tag_a = client.post("/tags", json={"name": "a"}, headers=auth_headers).json()
    tag_b = client.post("/tags", json={"name": "b"}, headers=auth_headers).json()
    client.post(f"/tasks/{t1['id']}/tags/{tag_a['id']}", headers=auth_headers)
    client.post(f"/tasks/{t2['id']}/tags/{tag_a['id']}", headers=auth_headers)
    client.post(f"/tasks/{t1['id']}/tags/{tag_b['id']}", headers=auth_headers)

    body = client.get("/stats", headers=auth_headers).json()
    assert body["top_tags"][0] == {"name": "a", "task_count": 2}
    assert body["top_tags"][1] == {"name": "b", "task_count": 1}


def test_stats_requires_api_key(client):
    response = client.get("/stats")
    assert response.status_code == 401


