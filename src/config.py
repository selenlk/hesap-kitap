"""Uygulama ayarları. Değerler .env dosyasından / ortam değişkenlerinden okunur."""

import os

DATABASE_URL: str = os.getenv(
    "DATABASE_URL", "postgresql://user:password@localhost:5432/appdb"
)
SECRET_KEY: str = os.getenv("SECRET_KEY", "degistirin")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
