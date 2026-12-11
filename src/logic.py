"""Hesap Kitap - saf iş mantığı.

Bu modül veritabanına ve HTTP katmanına DOKUNMAZ; yalnızca hesaplama yapar.
Tüm para değerleri kuruş cinsinden ``int``'tir (150,75 TL = 15075).
Hatalar özel istisnalarla bildirilir; API katmanı bunları HTTP kodlarına çevirir:

* ``InvalidSplitError``        -> 422 Unprocessable Entity
* ``SettlementConflictError``  -> 409 Conflict
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass


class InvalidSplitError(ValueError):
    """Geçersiz tutar, pay dağılımı veya üye bilgisi (HTTP 422)."""


class SettlementConflictError(Exception):
    """Mevcut borç/alacakla çelişen ödeme kaydı (HTTP 409)."""


@dataclass(frozen=True)
class ExpenseData:
    """Bir harcama: kim ödedi, toplam tutar ve üye başına pay (kuruş)."""

    paid_by: int
    amount_cents: int
    shares: Mapping[int, int]


@dataclass(frozen=True)
class SettlementData:
    """Bir hesaplaşma kaydı: ``from_member_id``, ``to_member_id``'ye ödeme yaptı."""

    from_member_id: int
    to_member_id: int
    amount_cents: int


@dataclass(frozen=True)
class Transfer:
    """Önerilen bir transfer: ``from_member_id``, ``to_member_id``'ye öder."""

    from_member_id: int
    to_member_id: int
    amount_cents: int


def split_equal(total_cents: int, member_ids: Iterable[int]) -> dict[int, int]:
    """Tutarı üyeler arasında eşit böler; kalan kuruşları ilk üyelere birer birer dağıtır.

    Örnek: 10000 kuruş / 3 kişi -> {1: 3334, 2: 3333, 3: 3333}. Toplam her zaman
    ``total_cents``'e eşittir. Dağıtım sırası üye numarasına göre sabittir.
    """
    ids = sorted(member_ids)
    if total_cents <= 0:
        raise InvalidSplitError("Tutar sıfırdan büyük olmalıdır.")
    if not ids:
        raise InvalidSplitError("En az bir üye seçilmelidir.")
    if len(set(ids)) != len(ids):
        raise InvalidSplitError("Aynı üye birden fazla kez seçilemez.")

    base, remainder = divmod(total_cents, len(ids))
    return {
        member_id: base + (1 if index < remainder else 0)
        for index, member_id in enumerate(ids)
    }


def validate_custom_split(total_cents: int, shares: Mapping[int, int]) -> None:
    """Özel tutarlı bölüşmeyi doğrular; geçersizse ``InvalidSplitError`` fırlatır."""
    if total_cents <= 0:
        raise InvalidSplitError("Tutar sıfırdan büyük olmalıdır.")
    if not shares:
        raise InvalidSplitError("En az bir üye için pay girilmelidir.")
    if any(share <= 0 for share in shares.values()):
        raise InvalidSplitError("Her pay sıfırdan büyük olmalıdır.")
    if sum(shares.values()) != total_cents:
        raise InvalidSplitError("Payların toplamı harcama tutarına eşit olmalıdır.")


def compute_balances(
    member_ids: Iterable[int],
    expenses: Iterable[ExpenseData],
    settlements: Iterable[SettlementData] = (),
) -> dict[int, int]:
    """Her üyenin net bakiyesini hesaplar (pozitif: alacaklı, negatif: borçlu).

    Net bakiye = ödediği harcamalar - payına düşenler + yaptığı ödemeler - aldığı ödemeler.
    Sonuçtaki bakiyelerin toplamı her zaman 0'dır.
    """
    balances = {member_id: 0 for member_id in member_ids}

    def _check(member_id: int) -> None:
        if member_id not in balances:
            raise InvalidSplitError(f"Üye {member_id} bu grubun üyesi değil.")

    for expense in expenses:
        validate_custom_split(expense.amount_cents, expense.shares)
        _check(expense.paid_by)
        balances[expense.paid_by] += expense.amount_cents
        for member_id, share in expense.shares.items():
            _check(member_id)
            balances[member_id] -= share

    for settlement in settlements:
        if settlement.amount_cents <= 0:
            raise InvalidSplitError("Ödeme tutarı sıfırdan büyük olmalıdır.")
        _check(settlement.from_member_id)
        _check(settlement.to_member_id)
        balances[settlement.from_member_id] += settlement.amount_cents
        balances[settlement.to_member_id] -= settlement.amount_cents

    return balances


def simplify(balances: Mapping[int, int]) -> list[Transfer]:
    """Borçları açgözlü (greedy) yöntemle az sayıda transferle kapatan öneri üretir.

    Her adımda en çok borçlu olan, en çok alacaklı olana ödeme yapar. n kişilik
    grupta en fazla n-1 transfer üretir. Mutlak minimum sayıyı garanti etmez
    (bkz. docs/02_ARCHITECTURE.md, ADR-08). Eşitlikte küçük üye numarası öne geçer.
    """
    if sum(balances.values()) != 0:
        raise ValueError("Bakiyelerin toplamı 0 olmalıdır.")

    debts = {member_id: -amount for member_id, amount in balances.items() if amount < 0}
    credits = {member_id: amount for member_id, amount in balances.items() if amount > 0}
    transfers: list[Transfer] = []

    while debts and credits:
        debtor = max(debts, key=lambda member_id: (debts[member_id], -member_id))
        creditor = max(credits, key=lambda member_id: (credits[member_id], -member_id))
        amount = min(debts[debtor], credits[creditor])
        transfers.append(Transfer(debtor, creditor, amount))

        debts[debtor] -= amount
        credits[creditor] -= amount
        if debts[debtor] == 0:
            del debts[debtor]
        if credits[creditor] == 0:
            del credits[creditor]

    return transfers


def validate_settlement(
    balances: Mapping[int, int],
    from_member_id: int,
    to_member_id: int,
    amount_cents: int,
) -> None:
    """Bir ödeme kaydının mevcut bakiyelerle uyumlu olup olmadığını denetler.

    * Tutar > 0, iki üye farklı ve grupta olmalı -> ``InvalidSplitError``
    * Ödeyen borcundan, alan alacağından fazlasını işleyemez -> ``SettlementConflictError``
    """
    if amount_cents <= 0:
        raise InvalidSplitError("Ödeme tutarı sıfırdan büyük olmalıdır.")
    if from_member_id == to_member_id:
        raise InvalidSplitError("Ödeyen ve alan aynı kişi olamaz.")
    for member_id in (from_member_id, to_member_id):
        if member_id not in balances:
            raise InvalidSplitError(f"Üye {member_id} bu grubun üyesi değil.")

    debt = max(0, -balances[from_member_id])
    credit = max(0, balances[to_member_id])
    if amount_cents > debt:
        raise SettlementConflictError("Ödeme tutarı ödeyenin borcundan fazla olamaz.")
    if amount_cents > credit:
        raise SettlementConflictError("Ödeme tutarı alanın alacağından fazla olamaz.")
