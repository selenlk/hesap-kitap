"""Uygulama ayarları. Değerler .env dosyasından / ortam değişkenlerinden okunur."""

import os


def _normalize_database_url(url: str) -> str:
    """Adresi, kurulu sürücüyle (psycopg2) çalışacak biçime getirir.

    Bazı platformlar ``postgres://`` verir; SQLAlchemy ise sürücü adını açıkça bekler.
    """
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg2://" + url[len(prefix) :]
    return url


DATABASE_URL: str = _normalize_database_url(
    os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/appdb")
)
SECRET_KEY: str = os.getenv("SECRET_KEY", "degistirin")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
