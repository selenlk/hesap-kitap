"""Hesap Kitap - FastAPI uygulamasının giriş noktası."""

import logging

from fastapi import FastAPI

from src import config

logging.basicConfig(
    level=config.LOG_LEVEL,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("hesap_kitap")

app = FastAPI(
    title="Hesap Kitap",
    description="Ortak gider bölüşme ve borç sadeleştirme API'si",
    version="0.1.0",
)


@app.get("/health", tags=["Sistem"])
def health() -> dict[str, str]:
    """Uygulamanın ayakta olduğunu bildirir."""
    logger.info("Health check çağrıldı")
    return {"status": "ok"}
