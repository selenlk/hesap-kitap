import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database import get_db
from src.main import app
from src.models import Base


@pytest.fixture
def client():
    """Her test için temiz, bellekte çalışan bir SQLite veritabanıyla API istemcisi."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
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


@pytest.fixture
def group_with_members(client):
    """Üç üyeli (Ali, Ayşe, Veli) hazır bir grup. (group_id, {ad: üye_id}) döndürür."""
    group_id = client.post("/groups", json={"name": "Kadıköy Evi"}).json()["id"]
    ids = {}
    for name in ("Ali", "Ayşe", "Veli"):
        response = client.post(f"/groups/{group_id}/members", json={"name": name})
        ids[name] = response.json()["id"]
    return group_id, ids
