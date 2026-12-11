"""Veritabanı bağlantısı ve oturum yönetimi."""

import logging
import time
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src import config
from src.models import Base

logger = logging.getLogger("hesap_kitap.db")

engine = create_engine(config.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Her istek için bir veritabanı oturumu açar ve işi bitince kapatır."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(retries: int = 10, delay_seconds: float = 2.0) -> bool:
    """Tabloları oluşturur. Veritabanı henüz hazır değilse birkaç kez yeniden dener."""
    for attempt in range(1, retries + 1):
        try:
            Base.metadata.create_all(bind=engine)
            logger.info("Veritabanı tabloları hazır.")
            return True
        except Exception as exc:  # noqa: BLE001 - bağlantı hatası türü sürücüye göre değişir
            logger.warning("Veritabanına bağlanılamadı (%s/%s): %s", attempt, retries, exc)
            time.sleep(delay_seconds)
    logger.error("Veritabanı hazırlanamadı; uygulama sınırlı modda çalışacak.")
    return False
