"""Bakiye, sadeleştirme önerisi ve hesaplaşma kayıtları."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src import logic
from src.models import Expense, Settlement
from src.schemas import BalanceOut, SettlementCreate, TransferOut
from src.services.group_service import get_group, lock_group


def _compute(db: Session, group_id: int) -> tuple[dict[int, int], dict[int, str]]:
    """Grubun net bakiyelerini ve üye adlarını döndürür."""
    group = get_group(db, group_id)
    names = {member.id: member.name for member in group.members}

    expenses = db.scalars(
        select(Expense).where(Expense.group_id == group_id).options(selectinload(Expense.shares))
    )
    expense_data = [
        logic.ExpenseData(
            paid_by=expense.paid_by,
            amount_cents=expense.amount_cents,
            shares={share.member_id: share.share_amount_cents for share in expense.shares},
        )
        for expense in expenses
    ]
    settlement_data = [
        logic.SettlementData(s.from_member_id, s.to_member_id, s.amount_cents)
        for s in db.scalars(select(Settlement).where(Settlement.group_id == group_id))
    ]
    balances = logic.compute_balances(names.keys(), expense_data, settlement_data)
    return balances, names


def get_balances(db: Session, group_id: int) -> list[BalanceOut]:
    balances, names = _compute(db, group_id)
    return [
        BalanceOut(member_id=member_id, name=names[member_id], balance_cents=balance)
        for member_id, balance in sorted(balances.items())
    ]


def suggest_settlements(db: Session, group_id: int) -> list[TransferOut]:
    balances, names = _compute(db, group_id)
    return [
        TransferOut(
            from_member_id=t.from_member_id,
            from_name=names[t.from_member_id],
            to_member_id=t.to_member_id,
            to_name=names[t.to_member_id],
            amount_cents=t.amount_cents,
        )
        for t in logic.simplify(balances)
    ]


def create_settlement(db: Session, group_id: int, data: SettlementCreate) -> Settlement:
    lock_group(db, group_id)
    balances, _ = _compute(db, group_id)
    logic.validate_settlement(balances, data.from_member_id, data.to_member_id, data.amount_cents)
    settlement = Settlement(
        group_id=group_id,
        from_member_id=data.from_member_id,
        to_member_id=data.to_member_id,
        amount_cents=data.amount_cents,
    )
    db.add(settlement)
    db.commit()
    return settlement


def list_settlements(db: Session, group_id: int) -> list[Settlement]:
    get_group(db, group_id)
    statement = select(Settlement).where(Settlement.group_id == group_id).order_by(Settlement.id)
    return list(db.scalars(statement))
