"""Bakiye ve hesaplaşma uç noktaları."""

from fastapi import APIRouter

from src.routers.deps import DbSession
from src.schemas import BalanceOut, SettlementCreate, SettlementOut, TransferOut
from src.services import settlement_service

router = APIRouter(prefix="/groups/{group_id}", tags=["Bakiye ve Hesaplaşma"])


@router.get("/balances", response_model=list[BalanceOut])
def get_balances(group_id: int, db: DbSession):
    return settlement_service.get_balances(db, group_id)


@router.get("/settlements/suggest", response_model=list[TransferOut])
def suggest_settlements(group_id: int, db: DbSession):
    return settlement_service.suggest_settlements(db, group_id)


@router.post("/settlements", response_model=SettlementOut, status_code=201)
def create_settlement(group_id: int, data: SettlementCreate, db: DbSession):
    return settlement_service.create_settlement(db, group_id, data)


@router.get("/settlements", response_model=list[SettlementOut])
def list_settlements(group_id: int, db: DbSession):
    return settlement_service.list_settlements(db, group_id)
