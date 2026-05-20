def test_create_tag(client, auth_headers):
    response = client.post("/tags", json={"name": "urgent"}, headers=auth_headers)
    assert response.status_code == 201
    assert response.json()["name"] == "urgent"


def test_create_duplicate_tag_returns_409(client, auth_headers):
    client.post("/tags", json={"name": "urgent"}, headers=auth_headers)
    response = client.post("/tags", json={"name": "urgent"}, headers=auth_headers)
    assert response.status_code == 409


def test_list_tags(client, auth_headers):
    for name in ("alpha", "beta", "charlie"):
        client.post("/tags", json={"name": name}, headers=auth_headers)
    response = client.get("/tags", headers=auth_headers)
    assert [t["name"] for t in response.json()] == ["alpha", "beta", "charlie"]


def test_delete_tag(client, auth_headers):
    created = client.post("/tags", json={"name": "junk"}, headers=auth_headers).json()
    response = client.delete(f"/tags/{created['id']}", headers=auth_headers)
    assert response.status_code == 204


def test_delete_unknown_tag_returns_404(client, auth_headers):
    response = client.delete("/tags/999", headers=auth_headers)
    assert response.status_code == 404


def test_attach_and_detach_tag(client, auth_headers):
    task = client.post("/tasks", json={"title": "t"}, headers=auth_headers).json()
    tag = client.post("/tags", json={"name": "x"}, headers=auth_headers).json()

    r = client.post(f"/tasks/{task['id']}/tags/{tag['id']}", headers=auth_headers)
    assert r.status_code == 204

    fetched = client.get(f"/tasks/{task['id']}", headers=auth_headers).json()
    assert [t["name"] for t in fetched["tags"]] == ["x"]

    r = client.delete(f"/tasks/{task['id']}/tags/{tag['id']}", headers=auth_headers)
    assert r.status_code == 204

    fetched = client.get(f"/tasks/{task['id']}", headers=auth_headers).json()
    assert fetched["tags"] == []


def test_attach_to_unknown_task_returns_404(client, auth_headers):
    tag = client.post("/tags", json={"name": "x"}, headers=auth_headers).json()
    response = client.post(f"/tasks/9999/tags/{tag['id']}", headers=auth_headers)
    assert response.status_code == 404


def test_attach_unknown_tag_returns_404(client, auth_headers):
    task = client.post("/tasks", json={"title": "t"}, headers=auth_headers).json()
    response = client.post(f"/tasks/{task['id']}/tags/9999", headers=auth_headers)
    assert response.status_code == 404
