from __future__ import annotations

import pytest

from scenium.contexts.ledger.domain.entities import LedgerLine
from scenium.contexts.ledger.domain.errors import (
    LedgerAccountOwnerNotAllowedError,
    LedgerAccountOwnerRequiredError,
    LedgerLineAccountCurrencyMismatchError,
    LedgerLineAmountNotPositiveError,
    LedgerRefEmptyError,
    LedgerSourceRefInvalidError,
)
from scenium.contexts.ledger.domain.primitives import LedgerOwnerRef
from scenium.contexts.ledger.domain.value_objects import (
    AccountOwnerType,
    LedgerAccountCode,
    LedgerAccountRef,
    LedgerDimensionRef,
    LedgerDirection,
    LedgerSourceRef,
)
from scenium.shared.domain.errors import NegativeMoneyError
from tests.ledger.unit.helpers import (
    ORG_REF,
    RUB,
    USD,
    account_ref,
    credit,
    debit,
    dimensions,
    line_id,
    money,
)


def test_source_ref_normalizes_strings() -> None:
    source = LedgerSourceRef(
        source_type=" payment.captured ",
        source_id=" payment-1 ",
        source_version=" v1 ",
    )

    assert source.source_type == "payment.captured"
    assert source.source_id == "payment-1"
    assert source.source_version == "v1"


def test_source_ref_empty_version_becomes_none() -> None:
    source = LedgerSourceRef(
        source_type="payment.captured",
        source_id="payment-1",
        source_version="  ",
    )

    assert source.source_version is None


@pytest.mark.parametrize(
    ("source_type", "source_id", "source_version"),
    [
        ("", "payment-1", None),
        ("   ", "payment-1", None),
        ("payment.captured", "", None),
        ("payment.captured", "   ", None),
        ("x" * 257, "payment-1", None),
        ("payment.captured", "x" * 257, None),
        ("payment.captured", "payment-1", "x" * 257),
    ],
)
def test_source_ref_rejects_invalid_values(
    source_type: str,
    source_id: str,
    source_version: str | None,
) -> None:
    with pytest.raises(LedgerSourceRefInvalidError):
        LedgerSourceRef(
            source_type=source_type,
            source_id=source_id,
            source_version=source_version,
        )


def test_dimension_ref_normalizes_value() -> None:
    assert LedgerDimensionRef(" event-1 ").value == "event-1"


@pytest.mark.parametrize("value", ["", "   "])
def test_dimension_ref_rejects_empty(value: str) -> None:
    with pytest.raises(LedgerRefEmptyError):
        LedgerDimensionRef(value)


@pytest.mark.parametrize(
    "code",
    [
        LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
        LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
    ],
)
def test_organizer_accounts_require_owner_ref(
    code: LedgerAccountCode,
) -> None:
    with pytest.raises(LedgerAccountOwnerRequiredError):
        LedgerAccountRef(
            account_code=code,
            owner_type=AccountOwnerType.ORGANIZER,
            owner_ref=None,
            currency=RUB,
        )


@pytest.mark.parametrize(
    "code",
    [
        LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
        LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
    ],
)
def test_organizer_accounts_accept_only_organizer_owner_type(
    code: LedgerAccountCode,
) -> None:
    with pytest.raises(LedgerAccountOwnerNotAllowedError):
        LedgerAccountRef(
            account_code=code,
            owner_type=AccountOwnerType.PLATFORM,
            owner_ref=ORG_REF,
            currency=RUB,
        )


@pytest.mark.parametrize(
    "code",
    [
        LedgerAccountCode.CASH_REFUND_RESERVE,
        LedgerAccountCode.CASH_PLATFORM_AVAILABLE,
        LedgerAccountCode.CASH_ADVANCE_COMMITTED,
        LedgerAccountCode.CASH_TAX_RESERVE_B2C,
        LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING,
        LedgerAccountCode.CASH_TAX_RESERVE_B2B_FINAL,
        LedgerAccountCode.CASH_PSP_REFUND_FEE_RESERVE,
        LedgerAccountCode.CASH_ORGANIZER_PAYOUT_READY,
        LedgerAccountCode.CASH_PLATFORM_WITHDRAWABLE,
        LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
        LedgerAccountCode.BUYER_SERVICE_FEE_REVENUE,
        LedgerAccountCode.ORGANIZER_AGENCY_FEE_REVENUE,
        LedgerAccountCode.PSP_ACQUIRING_EXPENSE,
        LedgerAccountCode.PSP_REFUND_EXPENSE,
        LedgerAccountCode.PLATFORM_PROMO_EXPENSE,
        LedgerAccountCode.TAX_EXPENSE_B2C,
        LedgerAccountCode.TAX_EXPENSE_B2B,
        LedgerAccountCode.RETAINED_EARNINGS,
        LedgerAccountCode.OWNER_DRAWINGS,
    ],
)
def test_platform_accounts_reject_owner_ref(code: LedgerAccountCode) -> None:
    with pytest.raises(LedgerAccountOwnerNotAllowedError):
        LedgerAccountRef(
            account_code=code,
            owner_type=AccountOwnerType.PLATFORM,
            owner_ref=LedgerOwnerRef("spoofed-owner"),
            currency=RUB,
        )


@pytest.mark.parametrize(
    "code",
    [
        LedgerAccountCode.TAX_PAYABLE_B2C,
        LedgerAccountCode.TAX_PAYABLE_B2B,
    ],
)
def test_tax_payable_accounts_accept_only_tax_authority_type(
    code: LedgerAccountCode,
) -> None:
    valid = LedgerAccountRef(
        account_code=code,
        owner_type=AccountOwnerType.TAX_AUTHORITY,
        owner_ref=None,
        currency=RUB,
    )

    assert valid.owner_type == AccountOwnerType.TAX_AUTHORITY

    with pytest.raises(LedgerAccountOwnerNotAllowedError):
        LedgerAccountRef(
            account_code=code,
            owner_type=AccountOwnerType.PLATFORM,
            owner_ref=None,
            currency=RUB,
        )

    with pytest.raises(LedgerAccountOwnerNotAllowedError):
        LedgerAccountRef(
            account_code=code,
            owner_type=AccountOwnerType.TAX_AUTHORITY,
            owner_ref=LedgerOwnerRef("tax-authority-1"),
            currency=RUB,
        )


def test_account_ref_keeps_currency_as_account_boundary() -> None:
    ref = account_ref(LedgerAccountCode.CASH_REFUND_RESERVE, currency=USD)

    assert ref.currency == USD


def test_ledger_line_rejects_zero_and_negative_amounts() -> None:
    with pytest.raises(LedgerLineAmountNotPositiveError):
        debit(LedgerAccountCode.CASH_REFUND_RESERVE, 0)

    with pytest.raises(NegativeMoneyError):
        credit(LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY, -1)


def test_ledger_line_rejects_amount_currency_mismatch() -> None:
    with pytest.raises(LedgerLineAccountCurrencyMismatchError):
        LedgerLine(
            line_id=line_id(),
            account_ref=account_ref(
                LedgerAccountCode.CASH_REFUND_RESERVE,
                currency=RUB,
            ),
            direction=LedgerDirection.DEBIT,
            amount=money(1000, USD),
            dimensions=dimensions(),
            memo=None,
        )


def test_ledger_line_normalizes_empty_memo_to_none() -> None:
    line = debit(
        LedgerAccountCode.CASH_REFUND_RESERVE,
        1000,
        memo="   ",
    )

    assert line.memo is None


def test_ledger_direction_switches_only_between_debit_and_credit() -> None:
    assert (
        LedgerDirection.switch(LedgerDirection.DEBIT) == LedgerDirection.CREDIT
    )
    assert (
        LedgerDirection.switch(LedgerDirection.CREDIT) == LedgerDirection.DEBIT
    )
