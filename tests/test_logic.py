import random

import pytest

from src.logic import (
    ExpenseData,
    InvalidSplitError,
    SettlementConflictError,
    SettlementData,
    Transfer,
    compute_balances,
    simplify,
    split_equal,
    validate_custom_split,
    validate_settlement,
)

# ---------- split_equal ----------


def test_split_equal_distributes_remainder_cents():
    assert split_equal(10000, [1, 2, 3]) == {1: 3334, 2: 3333, 3: 3333}


def test_split_equal_exact_division():
    assert split_equal(9000, [1, 2, 3]) == {1: 3000, 2: 3000, 3: 3000}


def test_split_equal_single_member_gets_everything():
    assert split_equal(12345, [7]) == {7: 12345}


def test_split_equal_is_independent_of_input_order():
    assert split_equal(10000, [3, 1, 2]) == split_equal(10000, [1, 2, 3])


def test_split_equal_one_cent_among_two():
    assert split_equal(1, [1, 2]) == {1: 1, 2: 0}


@pytest.mark.parametrize("total", [0, -1, -5000])
def test_split_equal_rejects_non_positive_amount(total):
    with pytest.raises(InvalidSplitError):
        split_equal(total, [1, 2])


def test_split_equal_rejects_empty_members():
    with pytest.raises(InvalidSplitError):
        split_equal(1000, [])


def test_split_equal_rejects_duplicate_members():
    with pytest.raises(InvalidSplitError):
        split_equal(1000, [1, 1, 2])


def test_split_equal_total_always_matches_for_many_cases():
    for total in range(1, 500):
        for count in range(1, 9):
            shares = split_equal(total, range(1, count + 1))
            assert sum(shares.values()) == total
            assert max(shares.values()) - min(shares.values()) <= 1


# ---------- validate_custom_split ----------


def test_custom_split_valid_passes():
    validate_custom_split(10000, {1: 7000, 2: 3000})


def test_custom_split_sum_mismatch_is_rejected():
    with pytest.raises(InvalidSplitError):
        validate_custom_split(10000, {1: 7000, 2: 2999})


def test_custom_split_rejects_zero_or_negative_share():
    with pytest.raises(InvalidSplitError):
        validate_custom_split(10000, {1: 10000, 2: 0})
    with pytest.raises(InvalidSplitError):
        validate_custom_split(10000, {1: 11000, 2: -1000})


@pytest.mark.parametrize("total", [0, -100])
def test_custom_split_rejects_non_positive_total(total):
    with pytest.raises(InvalidSplitError):
        validate_custom_split(total, {1: 100})


def test_custom_split_rejects_empty_shares():
    with pytest.raises(InvalidSplitError):
        validate_custom_split(1000, {})


# ---------- compute_balances ----------


def test_balances_example_from_prd():
    # Ali markete 300 TL, Ayşe faturaya 150 TL ödedi; 3 kişi eşit bölüşüyor.
    members = [1, 2, 3]  # 1=Ali, 2=Ayşe, 3=Veli
    expenses = [
        ExpenseData(paid_by=1, amount_cents=30000, shares=split_equal(30000, members)),
        ExpenseData(paid_by=2, amount_cents=15000, shares=split_equal(15000, members)),
    ]
    balances = compute_balances(members, expenses)
    assert balances == {1: 15000, 2: 0, 3: -15000}


def test_balances_without_expenses_are_zero():
    assert compute_balances([1, 2], []) == {1: 0, 2: 0}


def test_balances_include_settlements():
    members = [1, 2]
    expenses = [ExpenseData(paid_by=1, amount_cents=10000, shares={1: 5000, 2: 5000})]
    assert compute_balances(members, expenses) == {1: 5000, 2: -5000}

    settled = compute_balances(members, expenses, [SettlementData(2, 1, 5000)])
    assert settled == {1: 0, 2: 0}


def test_balances_payer_not_in_group_is_rejected():
    expenses = [ExpenseData(paid_by=99, amount_cents=1000, shares={1: 1000})]
    with pytest.raises(InvalidSplitError):
        compute_balances([1, 2], expenses)


def test_balances_share_member_not_in_group_is_rejected():
    expenses = [ExpenseData(paid_by=1, amount_cents=1000, shares={1: 500, 99: 500})]
    with pytest.raises(InvalidSplitError):
        compute_balances([1, 2], expenses)


def test_balances_invalid_expense_split_is_rejected():
    expenses = [ExpenseData(paid_by=1, amount_cents=1000, shares={1: 400, 2: 400})]
    with pytest.raises(InvalidSplitError):
        compute_balances([1, 2], expenses)


def test_balances_settlement_with_non_positive_amount_is_rejected():
    with pytest.raises(InvalidSplitError):
        compute_balances([1, 2], [], [SettlementData(1, 2, 0)])


# ---------- simplify ----------


def test_simplify_single_debt():
    assert simplify({1: 15000, 2: 0, 3: -15000}) == [Transfer(3, 1, 15000)]


def test_simplify_empty_when_everyone_is_even():
    assert simplify({1: 0, 2: 0}) == []


def test_simplify_rejects_unbalanced_input():
    with pytest.raises(ValueError):
        simplify({1: 100, 2: 0})


def test_simplify_multiple_debtors_and_creditors():
    balances = {1: 7000, 2: 3000, 3: -4000, 4: -6000}
    transfers = simplify(balances)
    assert len(transfers) <= len(balances) - 1
    assert _apply(balances, transfers) == {1: 0, 2: 0, 3: 0, 4: 0}


def test_simplify_is_deterministic():
    balances = {1: 5000, 2: 5000, 3: -5000, 4: -5000}
    assert simplify(balances) == simplify(dict(reversed(list(balances.items()))))


def test_simplify_random_groups_always_settle_to_zero():
    rng = random.Random(42)
    for _ in range(300):
        size = rng.randint(2, 8)
        members = list(range(1, size + 1))
        expenses = []
        for _ in range(rng.randint(1, 10)):
            payer = rng.choice(members)
            amount = rng.randint(1, 100000)
            participants = rng.sample(members, rng.randint(1, size))
            expenses.append(
                ExpenseData(payer, amount, split_equal(amount, participants)),
            )
        balances = compute_balances(members, expenses)
        assert sum(balances.values()) == 0

        transfers = simplify(balances)
        assert len(transfers) <= max(size - 1, 0)
        assert all(t.amount_cents > 0 for t in transfers)
        assert all(value == 0 for value in _apply(balances, transfers).values())


def _apply(balances, transfers):
    result = dict(balances)
    for t in transfers:
        result[t.from_member_id] += t.amount_cents
        result[t.to_member_id] -= t.amount_cents
    return result


# ---------- validate_settlement ----------


def test_settlement_within_debt_is_accepted():
    validate_settlement({1: 15000, 2: -15000}, from_member_id=2, to_member_id=1, amount_cents=15000)
    validate_settlement({1: 15000, 2: -15000}, from_member_id=2, to_member_id=1, amount_cents=1)


def test_settlement_exceeding_debt_is_conflict():
    with pytest.raises(SettlementConflictError):
        validate_settlement({1: 15000, 2: -15000}, 2, 1, 15001)


def test_settlement_exceeding_creditor_claim_is_conflict():
    balances = {1: 5000, 2: -20000, 3: 15000}
    with pytest.raises(SettlementConflictError):
        validate_settlement(balances, 2, 1, 6000)


def test_settlement_by_non_debtor_is_conflict():
    with pytest.raises(SettlementConflictError):
        validate_settlement({1: 15000, 2: 0, 3: -15000}, 2, 1, 100)


@pytest.mark.parametrize("amount", [0, -100])
def test_settlement_non_positive_amount_is_invalid(amount):
    with pytest.raises(InvalidSplitError):
        validate_settlement({1: 100, 2: -100}, 2, 1, amount)


def test_settlement_same_member_is_invalid():
    with pytest.raises(InvalidSplitError):
        validate_settlement({1: 100, 2: -100}, 1, 1, 50)


def test_settlement_unknown_member_is_invalid():
    with pytest.raises(InvalidSplitError):
        validate_settlement({1: 100, 2: -100}, 2, 99, 50)
