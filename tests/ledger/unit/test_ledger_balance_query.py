from __future__ import annotations

from datetime import datetime

import pytest

from scenium.contexts.ledger.application.dto import (
    LedgerBalanceGroupBy,
    LedgerBalanceQuery,
)
from scenium.contexts.ledger.application.errors import (
    LedgerBalanceQueryInvalidError,
    LedgerBalanceQueryTooBroadError,
)
from scenium.contexts.ledger.domain.primitives import LedgerOwnerRef
from scenium.contexts.ledger.domain.value_objects import (
    AccountOwnerType,
    LedgerAccountCode,
    LedgerDimensionRef,
    LedgerDimensions,
)
from tests.ledger.unit.helpers import RUB, USD, account_ref, dimensions


def test_balance_query_accepts_exact_account_ref() -> None:
    ref = account_ref(LedgerAccountCode.CASH_REFUND_RESERVE)

    query = LedgerBalanceQuery(
        currency=RUB,
        account_ref=ref,
        dimensions=dimensions(event="event-1"),
    )

    assert query.account_ref == ref
    assert query.currency == ref.currency


@pytest.mark.parametrize(
    "code",
    [
        LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
        LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
    ],
)
def test_balance_query_accepts_organizer_owned_account_filters(
    code: LedgerAccountCode,
) -> None:
    query = LedgerBalanceQuery(
        currency=RUB,
        account_code=code,
        owner_type=AccountOwnerType.ORGANIZER,
        owner_ref=LedgerOwnerRef("organizer-1"),
    )

    assert query.account_code == code


@pytest.mark.parametrize(
    "owner_type",
    [None, AccountOwnerType.PLATFORM, AccountOwnerType.TAX_AUTHORITY],
)
def test_balance_query_rejects_owner_ref_without_organizer_owner_type(
    owner_type: AccountOwnerType | None,
) -> None:
    with pytest.raises(LedgerBalanceQueryInvalidError):
        LedgerBalanceQuery(
            currency=RUB,
            account_code=LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
            owner_type=owner_type,
            owner_ref=LedgerOwnerRef("organizer-1"),
        )


@pytest.mark.parametrize(
    "code",
    [
        LedgerAccountCode.CASH_REFUND_RESERVE,
        LedgerAccountCode.TAX_PAYABLE_B2C,
        LedgerAccountCode.TAX_PAYABLE_B2B,
    ],
)
def test_balance_query_rejects_owner_ref_for_non_organizer_owned_accounts(
    code: LedgerAccountCode,
) -> None:
    with pytest.raises(LedgerBalanceQueryInvalidError):
        LedgerBalanceQuery(
            currency=RUB,
            account_code=code,
            owner_type=AccountOwnerType.ORGANIZER,
            owner_ref=LedgerOwnerRef("organizer-1"),
        )


@pytest.mark.parametrize(
    ("code", "owner_type"),
    [
        (
            LedgerAccountCode.TAX_PAYABLE_B2C,
            AccountOwnerType.PLATFORM,
        ),
        (
            LedgerAccountCode.CASH_REFUND_RESERVE,
            AccountOwnerType.ORGANIZER,
        ),
        (
            LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
            AccountOwnerType.TAX_AUTHORITY,
        ),
    ],
)
def test_balance_query_rejects_impossible_account_code_owner_type_pairs(
    code: LedgerAccountCode,
    owner_type: AccountOwnerType,
) -> None:
    with pytest.raises(LedgerBalanceQueryInvalidError):
        LedgerBalanceQuery(
            currency=RUB,
            account_code=code,
            owner_type=owner_type,
        )


def test_balance_query_rejects_mixed_account_filters() -> None:
    with pytest.raises(LedgerBalanceQueryInvalidError):
        LedgerBalanceQuery(
            currency=RUB,
            account_ref=account_ref(LedgerAccountCode.CASH_REFUND_RESERVE),
            account_code=LedgerAccountCode.CASH_REFUND_RESERVE,
        )


def test_balance_query_rejects_account_ref_currency_mismatch() -> None:
    with pytest.raises(LedgerBalanceQueryInvalidError):
        LedgerBalanceQuery(
            currency=RUB,
            account_ref=account_ref(
                LedgerAccountCode.CASH_REFUND_RESERVE,
                currency=USD,
            ),
        )


def test_balance_query_rejects_naive_as_of() -> None:
    with pytest.raises(LedgerBalanceQueryInvalidError):
        LedgerBalanceQuery(
            currency=RUB,
            account_code=LedgerAccountCode.CASH_REFUND_RESERVE,
            as_of=datetime(2026, 1, 1, 12, 0),  # noqa: DTZ001
        )


def test_balance_query_rejects_duplicate_group_by() -> None:
    with pytest.raises(LedgerBalanceQueryInvalidError):
        LedgerBalanceQuery(
            currency=RUB,
            account_code=LedgerAccountCode.CASH_REFUND_RESERVE,
            group_by=(LedgerBalanceGroupBy.EVENT, LedgerBalanceGroupBy.EVENT),
        )


def test_balance_query_rejects_too_broad_empty_query() -> None:
    with pytest.raises(LedgerBalanceQueryTooBroadError):
        LedgerBalanceQuery(currency=RUB)


def test_balance_query_allows_dimension_only_query() -> None:
    query = LedgerBalanceQuery(
        currency=RUB,
        dimensions=LedgerDimensions(event_ref=LedgerDimensionRef("event-1")),
    )

    assert query.dimensions.event_ref is not None
