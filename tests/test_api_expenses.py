def _expense(client, group_id, **overrides):
    payload = {"description": "Market", "amount_cents": 30000, "split_type": "equal"}
    payload.update(overrides)
    return client.post(f"/groups/{group_id}/expenses", json=payload)


def test_equal_split_distributes_remainder_cents(client, group_with_members):
    group_id, ids = group_with_members
    response = _expense(
        client,
        group_id,
        amount_cents=10000,
        paid_by=ids["Ali"],
        participant_ids=list(ids.values()),
    )
    assert response.status_code == 201
    shares = sorted(s["share_amount_cents"] for s in response.json()["shares"])
    assert shares == [3333, 3333, 3334]
    assert sum(shares) == 10000


def test_custom_split_is_saved(client, group_with_members):
    group_id, ids = group_with_members
    response = _expense(
        client,
        group_id,
        amount_cents=10000,
        paid_by=ids["Ali"],
        split_type="custom",
        shares=[
            {"member_id": ids["Ali"], "amount_cents": 7000},
            {"member_id": ids["Veli"], "amount_cents": 3000},
        ],
    )
    assert response.status_code == 201
    by_member = {s["member_id"]: s["share_amount_cents"] for s in response.json()["shares"]}
    assert by_member == {ids["Ali"]: 7000, ids["Veli"]: 3000}


def test_custom_split_sum_mismatch_is_422(client, group_with_members):
    group_id, ids = group_with_members
    response = _expense(
        client,
        group_id,
        amount_cents=10000,
        paid_by=ids["Ali"],
        split_type="custom",
        shares=[
            {"member_id": ids["Ali"], "amount_cents": 7000},
            {"member_id": ids["Veli"], "amount_cents": 2999},
        ],
    )
    assert response.status_code == 422
    assert "toplamı" in response.json()["detail"]


def test_mismatched_expense_is_not_saved(client, group_with_members):
    group_id, ids = group_with_members
    _expense(
        client,
        group_id,
        paid_by=ids["Ali"],
        split_type="custom",
        shares=[{"member_id": ids["Ali"], "amount_cents": 1}],
    )
    assert client.get(f"/groups/{group_id}/expenses").json() == []


def test_non_positive_amount_is_422(client, group_with_members):
    group_id, ids = group_with_members
    for amount in (0, -500):
        response = _expense(
            client,
            group_id,
            amount_cents=amount,
            paid_by=ids["Ali"],
            participant_ids=[ids["Ali"]],
        )
        assert response.status_code == 422


def test_payer_not_in_group_is_422(client, group_with_members):
    group_id, ids = group_with_members
    response = _expense(client, group_id, paid_by=9999, participant_ids=[ids["Ali"]])
    assert response.status_code == 422


def test_participant_not_in_group_is_422(client, group_with_members):
    group_id, ids = group_with_members
    response = _expense(
        client, group_id, paid_by=ids["Ali"], participant_ids=[ids["Ali"], 9999]
    )
    assert response.status_code == 422


def test_member_of_another_group_is_422(client, group_with_members):
    group_id, ids = group_with_members
    other = client.post("/groups", json={"name": "Başka"}).json()["id"]
    stranger = client.post(f"/groups/{other}/members", json={"name": "Yabancı"}).json()["id"]
    response = _expense(client, group_id, paid_by=ids["Ali"], participant_ids=[stranger])
    assert response.status_code == 422


def test_equal_split_without_participants_is_422(client, group_with_members):
    group_id, ids = group_with_members
    assert _expense(client, group_id, paid_by=ids["Ali"]).status_code == 422
    response = _expense(client, group_id, paid_by=ids["Ali"], participant_ids=[])
    assert response.status_code == 422


def test_duplicate_custom_share_member_is_422(client, group_with_members):
    group_id, ids = group_with_members
    response = _expense(
        client,
        group_id,
        amount_cents=1000,
        paid_by=ids["Ali"],
        split_type="custom",
        shares=[
            {"member_id": ids["Ali"], "amount_cents": 500},
            {"member_id": ids["Ali"], "amount_cents": 500},
        ],
    )
    assert response.status_code == 422


def test_expense_on_missing_group_is_404(client):
    response = _expense(client, 999, paid_by=1, participant_ids=[1])
    assert response.status_code == 404


def test_list_and_get_expense(client, group_with_members):
    group_id, ids = group_with_members
    created = _expense(
        client, group_id, paid_by=ids["Ali"], participant_ids=[ids["Ali"], ids["Ayşe"]]
    ).json()

    listed = client.get(f"/groups/{group_id}/expenses").json()
    assert [e["id"] for e in listed] == [created["id"]]

    fetched = client.get(f"/expenses/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["description"] == "Market"


def test_get_missing_expense_is_404(client):
    assert client.get("/expenses/999").status_code == 404
