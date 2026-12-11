def test_create_and_get_group(client):
    response = client.post("/groups", json={"name": "  Tatil  ", "description": "Bodrum"})
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Tatil"  # boşluklar temizlenir
    assert body["description"] == "Bodrum"

    fetched = client.get(f"/groups/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Tatil"


def test_list_groups(client):
    client.post("/groups", json={"name": "A"})
    client.post("/groups", json={"name": "B"})
    names = [g["name"] for g in client.get("/groups").json()]
    assert names == ["A", "B"]


def test_create_group_with_empty_name_is_422(client):
    assert client.post("/groups", json={"name": "   "}).status_code == 422
    assert client.post("/groups", json={}).status_code == 422


def test_get_missing_group_is_404(client):
    response = client.get("/groups/999")
    assert response.status_code == 404
    assert "bulunamadı" in response.json()["detail"]


def test_add_and_list_members(client):
    group_id = client.post("/groups", json={"name": "Ev"}).json()["id"]
    created = client.post(f"/groups/{group_id}/members", json={"name": "Ali"})
    assert created.status_code == 201
    assert created.json()["group_id"] == group_id

    members = client.get(f"/groups/{group_id}/members").json()
    assert [m["name"] for m in members] == ["Ali"]


def test_duplicate_member_name_is_409(client):
    group_id = client.post("/groups", json={"name": "Ev"}).json()["id"]
    client.post(f"/groups/{group_id}/members", json={"name": "Ali"})
    response = client.post(f"/groups/{group_id}/members", json={"name": "ali"})
    assert response.status_code == 409


def test_same_name_in_different_groups_is_allowed(client):
    first = client.post("/groups", json={"name": "Ev 1"}).json()["id"]
    second = client.post("/groups", json={"name": "Ev 2"}).json()["id"]
    assert client.post(f"/groups/{first}/members", json={"name": "Ali"}).status_code == 201
    assert client.post(f"/groups/{second}/members", json={"name": "Ali"}).status_code == 201


def test_member_endpoints_on_missing_group_are_404(client):
    assert client.post("/groups/999/members", json={"name": "Ali"}).status_code == 404
    assert client.get("/groups/999/members").status_code == 404
