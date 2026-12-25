"""Eşzamanlılık testi: gerçek PostgreSQL ister (SQLite satır kilidini desteklemez).

TEST_DATABASE_URL tanımlı değilse atlanır; CI'da PostgreSQL servisiyle çalışır.
"""

import os
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src import logic
from src.config import _normalize_database_url
from src.database import get_db
from src.main import app
from src.models import Base

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
PARALLEL_REQUESTS = 8

pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL, reason="TEST_DATABASE_URL tanımlı değil (PostgreSQL gerekir)"
)


@pytest.fixture
def pg_client():
    engine = create_engine(
        _normalize_database_url(TEST_DATABASE_URL), pool_size=PARALLEL_REQUESTS
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


def test_parallel_settlements_accept_only_one(pg_client, monkeypatch):
    group_id = pg_client.post("/groups", json={"name": "Yarış Testi"}).json()["id"]
    ali, veli = (
        pg_client.post(f"/groups/{group_id}/members", json={"name": name}).json()["id"]
        for name in ("Ali", "Veli")
    )
    expense = pg_client.post(
        f"/groups/{group_id}/expenses",
        json={
            "paid_by": ali,
            "amount_cents": 20000,
            "description": "Market",
            "split_type": "equal",
            "participant_ids": [ali, veli],
        },
    )
    assert expense.status_code == 201

    # Kontrol ile kayıt arasını uzat; kilit yoksa istekler kesin çakışsın.
    original_validate = logic.validate_settlement

    def slow_validate(*args, **kwargs):
        original_validate(*args, **kwargs)
        time.sleep(0.2)

    monkeypatch.setattr(logic, "validate_settlement", slow_validate)

    def pay(_):
        return pg_client.post(
            f"/groups/{group_id}/settlements",
            json={"from_member_id": veli, "to_member_id": ali, "amount_cents": 10000},
        ).status_code

    with ThreadPoolExecutor(max_workers=PARALLEL_REQUESTS) as pool:
        codes = sorted(pool.map(pay, range(PARALLEL_REQUESTS)))

    assert codes == [201] + [409] * (PARALLEL_REQUESTS - 1)
    balances = pg_client.get(f"/groups/{group_id}/balances").json()
    assert all(item["balance_cents"] == 0 for item in balances)