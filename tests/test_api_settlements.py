def _add_expense(client, group_id, payer, amount, participants):
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "description": "Harcama",
            "amount_cents": amount,
            "paid_by": payer,
            "split_type": "equal",
            "participant_ids": participants,
        },
    )
    assert response.status_code == 201
    return response.json()


def _prd_example(client, group_with_members):
    """PRD örneği: Ali markete 300 TL, Ayşe faturaya 150 TL ödedi; 3 kişi eşit bölüşüyor."""
    group_id, ids = group_with_members
    everyone = list(ids.values())
    _add_expense(client, group_id, ids["Ali"], 30000, everyone)
    _add_expense(client, group_id, ids["Ayşe"], 15000, everyone)
    return group_id, ids


def _balances(client, group_id):
    rows = client.get(f"/groups/{group_id}/balances").json()
    return {row["name"]: row["balance_cents"] for row in rows}


def test_balances_follow_prd_example(client, group_with_members):
    group_id, _ = _prd_example(client, group_with_members)
    balances = _balances(client, group_id)
    assert balances == {"Ali": 15000, "Ayşe": 0, "Veli": -15000}
    assert sum(balances.values()) == 0


def test_balances_of_empty_group_are_zero(client, group_with_members):
    group_id, _ = group_with_members
    assert set(_balances(client, group_id).values()) == {0}


def test_suggest_returns_single_transfer(client, group_with_members):
    group_id, ids = _prd_example(client, group_with_members)
    suggestions = client.get(f"/groups/{group_id}/settlements/suggest").json()
    assert suggestions == [
        {
            "from_member_id": ids["Veli"],
            "from_name": "Veli",
            "to_member_id": ids["Ali"],
            "to_name": "Ali",
            "amount_cents": 15000,
        }
    ]


def test_settlement_updates_balances(client, group_with_members):
    group_id, ids = _prd_example(client, group_with_members)
    response = client.post(
        f"/groups/{group_id}/settlements",
        json={"from_member_id": ids["Veli"], "to_member_id": ids["Ali"], "amount_cents": 5000},
    )
    assert response.status_code == 201
    assert _balances(client, group_id) == {"Ali": 10000, "Ayşe": 0, "Veli": -10000}


def test_full_settlement_clears_all_debts(client, group_with_members):
    group_id, ids = _prd_example(client, group_with_members)
    client.post(
        f"/groups/{group_id}/settlements",
        json={"from_member_id": ids["Veli"], "to_member_id": ids["Ali"], "amount_cents": 15000},
    )
    assert set(_balances(client, group_id).values()) == {0}
    assert client.get(f"/groups/{group_id}/settlements/suggest").json() == []


def test_settlement_exceeding_debt_is_409(client, group_with_members):
    group_id, ids = _prd_example(client, group_with_members)
    response = client.post(
        f"/groups/{group_id}/settlements",
        json={"from_member_id": ids["Veli"], "to_member_id": ids["Ali"], "amount_cents": 15001},
    )
    assert response.status_code == 409
    assert _balances(client, group_id) == {"Ali": 15000, "Ayşe": 0, "Veli": -15000}


def test_overpaying_after_full_settlement_is_409(client, group_with_members):
    group_id, ids = _prd_example(client, group_with_members)
    payload = {"from_member_id": ids["Veli"], "to_member_id": ids["Ali"], "amount_cents": 15000}
    assert client.post(f"/groups/{group_id}/settlements", json=payload).status_code == 201
    payload["amount_cents"] = 1
    assert client.post(f"/groups/{group_id}/settlements", json=payload).status_code == 409


def test_settlement_validation_errors_are_422(client, group_with_members):
    group_id, ids = _prd_example(client, group_with_members)
    url = f"/groups/{group_id}/settlements"
    ali, veli = ids["Ali"], ids["Veli"]

    zero = {"from_member_id": veli, "to_member_id": ali, "amount_cents": 0}
    assert client.post(url, json=zero).status_code == 422
    same = {"from_member_id": ali, "to_member_id": ali, "amount_cents": 100}
    assert client.post(url, json=same).status_code == 422
    stranger = {"from_member_id": veli, "to_member_id": 9999, "amount_cents": 100}
    assert client.post(url, json=stranger).status_code == 422


def test_list_settlements(client, group_with_members):
    group_id, ids = _prd_example(client, group_with_members)
    client.post(
        f"/groups/{group_id}/settlements",
        json={"from_member_id": ids["Veli"], "to_member_id": ids["Ali"], "amount_cents": 100},
    )
    listed = client.get(f"/groups/{group_id}/settlements").json()
    assert len(listed) == 1
    assert listed[0]["amount_cents"] == 100


def test_balance_endpoints_on_missing_group_are_404(client):
    assert client.get("/groups/999/balances").status_code == 404
    assert client.get("/groups/999/settlements/suggest").status_code == 404
    assert client.get("/groups/999/settlements").status_code == 404
    body = {"from_member_id": 1, "to_member_id": 2, "amount_cents": 100}
    assert client.post("/groups/999/settlements", json=body).status_code == 404


def test_balances_sum_to_zero_with_uneven_amounts(client, group_with_members):
    group_id, ids = group_with_members
    everyone = list(ids.values())
    _add_expense(client, group_id, ids["Ali"], 10000, everyone)  # 3334/3333/3333
    _add_expense(client, group_id, ids["Veli"], 9999, everyone)
    _add_expense(client, group_id, ids["Ayşe"], 1, [ids["Veli"]])
    balances = _balances(client, group_id)
    assert sum(balances.values()) == 0
