from scenium.contexts.ledger.application.treasury_reserves import (
    protected_treasury_minor,
)
from scenium.contexts.ledger.domain.value_objects import (
    LedgerAccountCode as Code,
)


def test_protection_counts_obligations_not_owner_estimate_or_bank_cash() -> (
    None
):
    balances = {
        Code.REFUNDABLE_PRINCIPAL_LIABILITY: 3_500_000,
        Code.ORGANIZER_CLEARED_PAYABLE: 5_000_000,
        Code.CASH_TAX_RESERVE_B2C: 500_000,
        Code.TAX_PAYABLE_B2C: 500_000,
        Code.CASH_REFUND_RESERVE: 3_400_000,
        Code.CASH_ORGANIZER_PAYOUT_READY: 5_000_000,
        Code.CASH_PLATFORM_WITHDRAWABLE: 800_000,
    }
    expected = 9_000_000
    assert protected_treasury_minor(balances) == expected
    balances[Code.CASH_PLATFORM_WITHDRAWABLE] = -999999
    balances[Code.CASH_PLATFORM_AVAILABLE] = -999999
    assert protected_treasury_minor(balances) == expected


def test_committed_payout_remains_protected_until_paid() -> None:
    before = {Code.ORGANIZER_CLEARED_PAYABLE: 5000}
    committed = {
        Code.ORGANIZER_CLEARED_PAYABLE: 3000,
        Code.ORGANIZER_PAYOUT_PENDING_PAYABLE: 2000,
        Code.CASH_ORGANIZER_PAYOUT_COMMITTED: 2000,
    }
    assert protected_treasury_minor(before) == protected_treasury_minor(
        committed
    )
    assert protected_treasury_minor(
        {Code.ORGANIZER_CLEARED_PAYABLE: 3000}
    ) < protected_treasury_minor(committed)


def test_future_tax_is_additional_to_final_tax_and_cash_drift_cannot_hide_due_tax() -> (
    None
):
    expected = 650
    assert (
        protected_treasury_minor(
            {
                Code.CASH_TAX_RESERVE_B2B_PENDING: 100,
                Code.CASH_TAX_RESERVE_B2B_FINAL: 200,
                Code.TAX_PAYABLE_B2B: 400,
                Code.CASH_TAX_RESERVE_B2C: 150,
                Code.TAX_PAYABLE_B2C: 100,
            }
        )
        == expected
    )


def test_other_committed_reserves_and_negative_balances() -> None:
    expected = 120
    assert (
        protected_treasury_minor(
            {
                Code.REFUNDABLE_PRINCIPAL_LIABILITY: 100,
                Code.ORGANIZER_CLEARED_PAYABLE: -1000,
                Code.CASH_ADVANCE_COMMITTED: 15,
                Code.CASH_PSP_REFUND_FEE_RESERVE: 5,
                Code.CASH_TAX_RESERVE_B2B_PENDING: -999,
            }
        )
        == expected
    )
    assert protected_treasury_minor({}) == 0


def test_order_operating_capital_is_not_available_for_owner_withdrawal() -> (
    None
):
    expected = 1605
    assert (
        protected_treasury_minor(
            {
                Code.CASH_PLATFORM_OPERATING_RESERVE: 605,
                Code.REFUNDABLE_PRINCIPAL_LIABILITY: 1000,
                Code.CASH_PLATFORM_WITHDRAWABLE: 9000,
            }
        )
        == expected
    )


def test_unfunded_rounding_liability_is_protected_from_owner_drawings() -> (
    None
):
    balances = {
        Code.CASH_TAX_RESERVE_B2B_FINAL: 180,
        Code.TAX_PAYABLE_B2B: 180,
        Code.TAX_ROUNDING_PAYABLE: 1,
    }
    assert protected_treasury_minor(balances) == 181  # noqa: PLR2004
    balances[Code.CASH_TAX_ROUNDING_FINAL] = 1
    assert protected_treasury_minor(balances) == 181  # noqa: PLR2004
    balances[Code.CASH_TAX_ROUNDING_PENDING] = 2
    assert protected_treasury_minor(balances) == 183  # noqa: PLR2004


def test_gateway_platform_promo_commitment_is_protected_before_sale() -> None:
    committed_minor = 4_500
    assert (
        protected_treasury_minor(
            {Code.CASH_PLATFORM_PROMO_COMMITTED: committed_minor}
        )
        == committed_minor
    )
