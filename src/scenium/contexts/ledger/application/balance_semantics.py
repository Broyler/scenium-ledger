# contexts/ledger/application/balance_semantics.py

from scenium.contexts.ledger.domain.value_objects import (
    LedgerAccountCode,
    LedgerDirection,
)

CASH_ACCOUNT_CODES = frozenset(
    {
        LedgerAccountCode.CASH_REFUND_RESERVE,
        LedgerAccountCode.CASH_REFUND_COMMITTED,
        LedgerAccountCode.CASH_REFUND_FEE_COMMITTED,
        LedgerAccountCode.CASH_PLATFORM_AVAILABLE,
        LedgerAccountCode.CASH_PLATFORM_PROMO_COMMITTED,
        LedgerAccountCode.CASH_ADVANCE_COMMITTED,
        LedgerAccountCode.CASH_PRINCIPAL_ADVANCE_COMMITTED,
        LedgerAccountCode.CASH_TAX_RESERVE_B2C,
        LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING,
        LedgerAccountCode.CASH_TAX_RESERVE_B2B_FINAL,
        LedgerAccountCode.CASH_TAX_ROUNDING_PENDING,
        LedgerAccountCode.CASH_TAX_ROUNDING_FINAL,
        LedgerAccountCode.CASH_PSP_REFUND_FEE_RESERVE,
        LedgerAccountCode.CASH_ORGANIZER_PAYOUT_READY,
        LedgerAccountCode.CASH_ORGANIZER_PAYOUT_COMMITTED,
        LedgerAccountCode.CASH_PLATFORM_WITHDRAWABLE,
        LedgerAccountCode.CASH_PLATFORM_OPERATING_RESERVE,
        LedgerAccountCode.CASH_PLATFORM_FUNDED_SALE_RESERVE,
    }
)

DEBIT_POSITIVE_ACCOUNT_CODES = frozenset(
    {
        *CASH_ACCOUNT_CODES,
        LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
        LedgerAccountCode.ORGANIZER_PRINCIPAL_ADVANCE_RECEIVABLE,
        LedgerAccountCode.PSP_ACQUIRING_EXPENSE,
        LedgerAccountCode.PSP_REFUND_EXPENSE,
        LedgerAccountCode.PAYOUT_PROVIDER_FEE_EXPENSE,
        LedgerAccountCode.PLATFORM_PROMO_EXPENSE,
        LedgerAccountCode.CDEK_DELIVERY_EXPENSE,
        LedgerAccountCode.REDSMS_EXPENSE,
        LedgerAccountCode.TELECOMMUNICATION_EXPENSE,
        LedgerAccountCode.HOTLINE_EXPENSE,
        LedgerAccountCode.OTHER_OPERATING_EXPENSE,
        LedgerAccountCode.TAX_EXPENSE_B2C,
        LedgerAccountCode.TAX_EXPENSE_B2B,
        LedgerAccountCode.TAX_ROUNDING_EXPENSE,
        LedgerAccountCode.OWNER_DRAWINGS,
    }
)


def signed_balance_amount_minor(
    account_code: LedgerAccountCode,
    direction: LedgerDirection,
    amount_minor: int,
) -> int:
    """Возвращает signed вклад line по normal balance account code."""
    debit_positive = account_code in DEBIT_POSITIVE_ACCOUNT_CODES
    positive = direction == (
        LedgerDirection.DEBIT if debit_positive else LedgerDirection.CREDIT
    )
    return amount_minor if positive else -amount_minor
