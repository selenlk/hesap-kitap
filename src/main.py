"""Hesap Kitap - FastAPI uygulamasının giriş noktası."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from src import config
from src.database import init_db
from src.errors import ConflictError, NotFoundError
from src.logic import InvalidSplitError, SettlementConflictError
from src.routers import expenses, groups, settlements
from src.routers.deps import DbSession

logging.basicConfig(
    level=config.LOG_LEVEL,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("hesap_kitap")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Hesap Kitap",
    description="Ortak gider bölüşme ve borç sadeleştirme API'si. Para birimi: kuruş.",
    version="0.2.0",
    lifespan=lifespan,
)

app.include_router(groups.router)
app.include_router(expenses.router)
app.include_router(settlements.router)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


def _error(status_code: int, exc: Exception) -> JSONResponse:
    logger.info("%s: %s", type(exc).__name__, exc)
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


@app.exception_handler(NotFoundError)
async def handle_not_found(_: Request, exc: NotFoundError) -> JSONResponse:
    return _error(404, exc)


@app.exception_handler(InvalidSplitError)
async def handle_invalid(_: Request, exc: InvalidSplitError) -> JSONResponse:
    return _error(422, exc)


@app.exception_handler(SettlementConflictError)
async def handle_settlement_conflict(_: Request, exc: SettlementConflictError) -> JSONResponse:
    return _error(409, exc)


@app.exception_handler(ConflictError)
async def handle_conflict(_: Request, exc: ConflictError) -> JSONResponse:
    return _error(409, exc)


@app.get("/health", tags=["Sistem"])
def health(db: DbSession):
    """Uygulamanın ve veritabanı bağlantısının durumunu bildirir."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Health check: veritabanına erişilemiyor")
        return JSONResponse(status_code=503, content={"status": "degraded", "database": "error"})
    return {"status": "ok", "database": "ok"}
