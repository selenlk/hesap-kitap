from src.config import _normalize_database_url


def test_postgres_scheme_is_normalized_for_psycopg2():
    expected = "postgresql+psycopg2://u:p@host:5432/db"
    assert _normalize_database_url("postgres://u:p@host:5432/db") == expected
    assert _normalize_database_url("postgresql://u:p@host:5432/db") == expected


def test_other_urls_are_left_unchanged():
    assert _normalize_database_url("sqlite://") == "sqlite://"
    already = "postgresql+psycopg2://u:p@host/db"
    assert _normalize_database_url(already) == already
