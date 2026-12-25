"""Harcama işlemleri."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src.errors import NotFoundError
from src.logic import InvalidSplitError, split_equal, validate_custom_split
from src.models import Expense, ExpenseShare
from src.schemas import ExpenseCreate
from src.services.group_service import get_group, lock_group


def create_expense(db: Session, group_id: int, data: ExpenseCreate) -> Expense:
    group = lock_group(db, group_id)
    member_ids = {member.id for member in group.members}

    if data.paid_by not in member_ids:
        raise InvalidSplitError(f"Ödeyen üye {data.paid_by} bu grubun üyesi değil.")

    if data.split_type == "equal":
        shares = split_equal(data.amount_cents, data.participant_ids or [])
    else:
        shares = {}
        for item in data.shares or []:
            if item.member_id in shares:
                raise InvalidSplitError(f"Üye {item.member_id} için birden fazla pay girildi.")
            shares[item.member_id] = item.amount_cents
        validate_custom_split(data.amount_cents, shares)

    unknown = set(shares) - member_ids
    if unknown:
        raise InvalidSplitError(f"Üye(ler) {sorted(unknown)} bu grubun üyesi değil.")

    expense = Expense(
        group_id=group.id,
        paid_by=data.paid_by,
        description=data.description,
        amount_cents=data.amount_cents,
        expense_date=data.expense_date or date.today(),
        shares=[
            ExpenseShare(member_id=member_id, share_amount_cents=amount)
            for member_id, amount in sorted(shares.items())
        ],
    )
    db.add(expense)
    db.commit()
    return expense


def list_expenses(db: Session, group_id: int) -> list[Expense]:
    get_group(db, group_id)
    statement = (
        select(Expense)
        .where(Expense.group_id == group_id)
        .options(selectinload(Expense.shares))
        .order_by(Expense.id)
    )
    return list(db.scalars(statement))


def get_expense(db: Session, expense_id: int) -> Expense:
    expense = db.get(Expense, expense_id)
    if expense is None:
        raise NotFoundError(f"Harcama {expense_id} bulunamadı.")
    return expense
