"""Harcama uç noktaları."""

from fastapi import APIRouter

from src.routers.deps import DbSession
from src.schemas import ExpenseCreate, ExpenseOut
from src.services import expense_service

router = APIRouter(tags=["Harcamalar"])


@router.post("/groups/{group_id}/expenses", response_model=ExpenseOut, status_code=201)
def create_expense(group_id: int, data: ExpenseCreate, db: DbSession):
    return expense_service.create_expense(db, group_id, data)


@router.get("/groups/{group_id}/expenses", response_model=list[ExpenseOut])
def list_expenses(group_id: int, db: DbSession):
    return expense_service.list_expenses(db, group_id)


@router.get("/expenses/{expense_id}", response_model=ExpenseOut)
def get_expense(expense_id: int, db: DbSession):
    return expense_service.get_expense(db, expense_id)
