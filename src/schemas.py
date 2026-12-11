"""Pydantic istek ve yanıt şemaları. Para alanları kuruş cinsinden tam sayıdır."""

from datetime import date, datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_AMOUNT_CENTS = 1_000_000_000  # 10 milyon TL


class _Base(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Grup ve üye ----------


class GroupCreate(_Base):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)


class GroupOut(_Out):
    id: int
    name: str
    description: str | None
    created_at: datetime


class MemberCreate(_Base):
    name: str = Field(min_length=1, max_length=100)


class MemberOut(_Out):
    id: int
    group_id: int
    name: str
    created_at: datetime


# ---------- Harcama ----------


class ShareInput(BaseModel):
    member_id: int
    amount_cents: int


class ExpenseCreate(_Base):
    description: str = Field(min_length=1, max_length=200)
    amount_cents: int = Field(gt=0, le=MAX_AMOUNT_CENTS)
    paid_by: int
    expense_date: date | None = None
    split_type: Literal["equal", "custom"] = "equal"
    participant_ids: list[int] | None = None  # equal için
    shares: list[ShareInput] | None = None  # custom için

    @model_validator(mode="after")
    def _check_split_fields(self) -> Self:
        if self.split_type == "equal" and not self.participant_ids:
            raise ValueError("Eşit bölüşme için participant_ids gereklidir.")
        if self.split_type == "custom" and not self.shares:
            raise ValueError("Özel bölüşme için shares gereklidir.")
        return self


class ShareOut(_Out):
    member_id: int
    share_amount_cents: int


class ExpenseOut(_Out):
    id: int
    group_id: int
    paid_by: int
    description: str
    amount_cents: int
    expense_date: date
    created_at: datetime
    shares: list[ShareOut]


# ---------- Bakiye ve hesaplaşma ----------


class BalanceOut(BaseModel):
    member_id: int
    name: str
    balance_cents: int


class TransferOut(BaseModel):
    from_member_id: int
    from_name: str
    to_member_id: int
    to_name: str
    amount_cents: int


class SettlementCreate(BaseModel):
    from_member_id: int
    to_member_id: int
    amount_cents: int = Field(gt=0, le=MAX_AMOUNT_CENTS)


class SettlementOut(_Out):
    id: int
    group_id: int
    from_member_id: int
    to_member_id: int
    amount_cents: int
    created_at: datetime
