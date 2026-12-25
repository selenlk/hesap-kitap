"""Veritabanı başlangıcı ve oturum yönetimi testleri (gerçek veritabanı gerekmez)."""

from unittest.mock import MagicMock

import pytest

from src import database


@pytest.fixture
def fake_startup(monkeypatch):
    """Tablo oluşturma ve bekleme adımlarını sahteleriyle değiştirir."""
    create_all = MagicMock()
    sleep = MagicMock()
    monkeypatch.setattr(database.Base.metadata, "create_all", create_all)
    monkeypatch.setattr(database.time, "sleep", sleep)
    return create_all, sleep


def test_init_db_succeeds_on_first_attempt(fake_startup):
    create_all, sleep = fake_startup

    assert database.init_db() is True

    create_all.assert_called_once_with(bind=database.engine)
    sleep.assert_not_called()


def test_init_db_retries_until_database_is_ready(fake_startup):
    create_all, sleep = fake_startup
    create_all.side_effect = [OSError("hazır değil"), OSError("hazır değil"), None]

    assert database.init_db(retries=5, delay_seconds=2.0) is True

    assert create_all.call_count == 3
    assert [call.args for call in sleep.call_args_list] == [(2.0,), (2.0,)]


def test_init_db_gives_up_after_all_retries(fake_startup):
    create_all, _ = fake_startup
    create_all.side_effect = OSError("bağlantı yok")

    assert database.init_db(retries=3, delay_seconds=0) is False

    assert create_all.call_count == 3


def test_get_db_closes_session_after_request(monkeypatch):
    session = MagicMock()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)

    dependency = database.get_db()
    assert next(dependency) is session
    session.close.assert_not_called()

    dependency.close()
    session.close.assert_called_once_with()