"""Known obligations protected from owner distributions, not bank cash."""

from collections.abc import Mapping

from scenium.contexts.ledger.domain.value_objects import LedgerAccountCode

PROTECTED_TREASURY_CODES = (
    LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
    LedgerAccountCode.ORGANIZER_PLATFORM_FUNDED_SALE_PAYABLE,
    LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
    LedgerAccountCode.ORGANIZER_PAYOUT_PENDING_PAYABLE,
    LedgerAccountCode.CASH_TAX_RESERVE_B2C,
    LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING,
    LedgerAccountCode.CASH_TAX_RESERVE_B2B_FINAL,
    LedgerAccountCode.TAX_PAYABLE_B2C,
    LedgerAccountCode.TAX_PAYABLE_B2B,
    LedgerAccountCode.CASH_TAX_ROUNDING_PENDING,
    LedgerAccountCode.CASH_TAX_ROUNDING_FINAL,
    LedgerAccountCode.TAX_ROUNDING_PAYABLE,
    LedgerAccountCode.CASH_ADVANCE_COMMITTED,
    LedgerAccountCode.CASH_PRINCIPAL_ADVANCE_COMMITTED,
    LedgerAccountCode.CASH_PSP_REFUND_FEE_RESERVE,
    LedgerAccountCode.CASH_PLATFORM_OPERATING_RESERVE,
    LedgerAccountCode.CASH_PLATFORM_PROMO_COMMITTED,
)


def protected_treasury_minor(balances: Mapping[LedgerAccountCode, int]) -> int:
    """Count liabilities once, independently of estimated owner earnings."""

    def positive(code: LedgerAccountCode) -> int:
        return max(0, balances.get(code, 0))

    tax_b2c = max(
        positive(LedgerAccountCode.CASH_TAX_RESERVE_B2C),
        positive(LedgerAccountCode.TAX_PAYABLE_B2C),
    )
    tax_b2b = positive(LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING) + max(
        positive(LedgerAccountCode.CASH_TAX_RESERVE_B2B_FINAL),
        positive(LedgerAccountCode.TAX_PAYABLE_B2B),
    )
    rounding = positive(LedgerAccountCode.CASH_TAX_ROUNDING_PENDING) + max(
        positive(LedgerAccountCode.CASH_TAX_ROUNDING_FINAL),
        positive(LedgerAccountCode.TAX_ROUNDING_PAYABLE),
    )
    # Cash backing principal/payables is not an additional obligation.
    return (
        tax_b2c
        + tax_b2b
        + rounding
        + sum(
            positive(code)
            for code in (
                LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
                LedgerAccountCode.ORGANIZER_PLATFORM_FUNDED_SALE_PAYABLE,
                LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
                LedgerAccountCode.ORGANIZER_PAYOUT_PENDING_PAYABLE,
                LedgerAccountCode.CASH_ADVANCE_COMMITTED,
                LedgerAccountCode.CASH_PRINCIPAL_ADVANCE_COMMITTED,
                LedgerAccountCode.CASH_PSP_REFUND_FEE_RESERVE,
                LedgerAccountCode.CASH_PLATFORM_OPERATING_RESERVE,
                LedgerAccountCode.CASH_PLATFORM_PROMO_COMMITTED,
            )
        )
    )
