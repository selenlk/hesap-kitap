from sqlalchemy.exc import OperationalError

from src.database import get_db
from src.main import app


def test_health_returns_ok_with_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_reports_degraded_when_database_is_down(client):
    class BrokenSession:
        def execute(self, *args, **kwargs):
            raise OperationalError("SELECT 1", {}, Exception("bağlantı yok"))

    def broken_db():
        yield BrokenSession()

    app.dependency_overrides[get_db] = broken_db
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "error"}


def test_unknown_route_returns_404(client):
    assert client.get("/olmayan-bir-adres").status_code == 404
