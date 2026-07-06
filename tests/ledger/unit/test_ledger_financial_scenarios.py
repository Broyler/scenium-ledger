from __future__ import annotations

# ruff: noqa: PLR2004
from scenium.contexts.ledger.domain.aggregates.journal_entry import (
    JournalEntry,
)
from scenium.contexts.ledger.domain.value_objects import LedgerAccountCode
from tests.ledger.unit.helpers import (
    LATER,
    credit,
    debit,
    dimensions,
    entry_from_lines,
    entry_id,
    idempotency_key,
    line_ids,
    project,
    source_ref,
)


def payment_captured_7_3_entry() -> JournalEntry:
    """10 tickets: face 10000 RUB, buyer fee 7%, organizer fee 3%."""
    return entry_from_lines(
        debit(LedgerAccountCode.CASH_REFUND_RESERVE, 1_000_000),
        debit(LedgerAccountCode.CASH_PLATFORM_AVAILABLE, 37_250),
        debit(LedgerAccountCode.CASH_TAX_RESERVE_B2C, 4_200),
        debit(LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING, 1_800),
        debit(LedgerAccountCode.PSP_ACQUIRING_EXPENSE, 26_750),
        credit(LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY, 1_000_000),
        credit(LedgerAccountCode.BUYER_SERVICE_FEE_REVENUE, 70_000),
        source_id="payment-7-3",
        source_type="payment.captured",
    )


def tax_b2c_entry(amount_minor: int = 4_200) -> JournalEntry:
    return entry_from_lines(
        debit(LedgerAccountCode.TAX_EXPENSE_B2C, amount_minor),
        credit(LedgerAccountCode.TAX_PAYABLE_B2C, amount_minor),
        source_id="tax-b2c",
        source_type="settlement.tax.reserve_b2c",
    )


def refund_principal_entry(
    refund_no: int,
    amount_minor: int = 100_000,
) -> JournalEntry:
    return entry_from_lines(
        debit(LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY, amount_minor),
        credit(LedgerAccountCode.CASH_REFUND_RESERVE, amount_minor),
        source_id=f"refund-principal-{refund_no}",
        source_type="refund.completed",
    )


def release_b2b_pending_tax_entry(
    refund_no: int,
    amount_minor: int = 180,
) -> JournalEntry:
    return entry_from_lines(
        debit(LedgerAccountCode.CASH_PLATFORM_AVAILABLE, amount_minor),
        credit(LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING, amount_minor),
        source_id=f"refund-b2b-tax-release-{refund_no}",
        source_type="refund.b2b_tax_released",
    )


def advance_paid_entry(amount_minor: int = 20_000) -> JournalEntry:
    return entry_from_lines(
        debit(LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE, amount_minor),
        credit(LedgerAccountCode.CASH_PLATFORM_AVAILABLE, amount_minor),
        source_id="advance-paid",
        source_type="organizer.advance_paid",
    )


def clearance_entries_after_two_refunds() -> tuple[JournalEntry, ...]:
    return (
        entry_from_lines(
            debit(LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY, 800_000),
            credit(LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE, 776_000),
            credit(LedgerAccountCode.ORGANIZER_AGENCY_FEE_REVENUE, 24_000),
            source_id="event-clearance-payable",
            source_type="event.cleared",
        ),
        entry_from_lines(
            debit(LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE, 20_000),
            credit(LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE, 20_000),
            source_id="event-clearance-advance-offset",
            source_type="event.advance_offset",
        ),
        entry_from_lines(
            debit(LedgerAccountCode.CASH_TAX_RESERVE_B2B_FINAL, 1_440),
            credit(LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING, 1_440),
            source_id="event-clearance-tax-reserve",
            source_type="event.b2b_tax_finalized",
        ),
        entry_from_lines(
            debit(LedgerAccountCode.TAX_EXPENSE_B2B, 1_440),
            credit(LedgerAccountCode.TAX_PAYABLE_B2B, 1_440),
            source_id="event-clearance-tax-payable",
            source_type="event.b2b_tax_payable",
        ),
        entry_from_lines(
            debit(LedgerAccountCode.CASH_ORGANIZER_PAYOUT_READY, 756_000),
            debit(LedgerAccountCode.CASH_PLATFORM_WITHDRAWABLE, 44_000),
            credit(LedgerAccountCode.CASH_REFUND_RESERVE, 800_000),
            source_id="event-clearance-cash-reclass",
            source_type="event.cash_reclassified",
        ),
        entry_from_lines(
            debit(LedgerAccountCode.CASH_PLATFORM_WITHDRAWABLE, 17_610),
            credit(LedgerAccountCode.CASH_PLATFORM_AVAILABLE, 17_610),
            source_id="event-clearance-platform-available-cleared",
            source_type="event.platform_cash_cleared",
        ),
    )


def final_payout_entry(amount_minor: int = 756_000) -> JournalEntry:
    return entry_from_lines(
        debit(LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE, amount_minor),
        credit(LedgerAccountCode.CASH_ORGANIZER_PAYOUT_READY, amount_minor),
        source_id="organizer-final-payout",
        source_type="organizer.payout_paid",
    )


def test_dirty_7_3_refunds_advance_clearance_path() -> None:
    entries = [
        payment_captured_7_3_entry(),
        tax_b2c_entry(),
        refund_principal_entry(1),
        release_b2b_pending_tax_entry(1),
        advance_paid_entry(),
        refund_principal_entry(2),
        release_b2b_pending_tax_entry(2),
        *clearance_entries_after_two_refunds(),
    ]

    balances = project(entries)

    assert balances.by_code(LedgerAccountCode.CASH_REFUND_RESERVE) == 0
    assert (
        balances.by_code(LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY) == 0
    )
    assert (
        balances.by_code(LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE) == 0
    )
    assert (
        balances.by_code(LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING) == 0
    )
    assert (
        balances.by_code(LedgerAccountCode.CASH_ORGANIZER_PAYOUT_READY)
        == 756_000
    )
    assert (
        balances.by_code(LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE)
        == 756_000
    )
    assert (
        balances.by_code(LedgerAccountCode.CASH_PLATFORM_WITHDRAWABLE)
        == 61_610
    )
    assert balances.by_code(LedgerAccountCode.CASH_PLATFORM_AVAILABLE) == 0
    assert balances.by_code(LedgerAccountCode.CASH_TAX_RESERVE_B2C) == 4_200
    assert (
        balances.by_code(LedgerAccountCode.CASH_TAX_RESERVE_B2B_FINAL) == 1_440
    )
    assert (
        balances.by_code(LedgerAccountCode.BUYER_SERVICE_FEE_REVENUE) == 70_000
    )
    assert (
        balances.by_code(LedgerAccountCode.ORGANIZER_AGENCY_FEE_REVENUE)
        == 24_000
    )


def test_dirty_path_after_final_payout_clears_payable() -> None:
    entries = [
        payment_captured_7_3_entry(),
        tax_b2c_entry(),
        refund_principal_entry(1),
        release_b2b_pending_tax_entry(1),
        advance_paid_entry(),
        refund_principal_entry(2),
        release_b2b_pending_tax_entry(2),
        *clearance_entries_after_two_refunds(),
        final_payout_entry(),
    ]

    balances = project(entries)

    assert balances.by_code(LedgerAccountCode.CASH_ORGANIZER_PAYOUT_READY) == 0
    assert balances.by_code(LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE) == 0
    assert (
        balances.by_code(LedgerAccountCode.CASH_PLATFORM_WITHDRAWABLE)
        == 61_610
    )
    assert balances.by_code(LedgerAccountCode.CASH_REFUND_RESERVE) == 0
    assert (
        balances.by_code(LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY) == 0
    )


def test_full_refund_10_0_keeps_buyer_fee_only() -> None:
    payment = entry_from_lines(
        debit(LedgerAccountCode.CASH_REFUND_RESERVE, 100_000),
        debit(LedgerAccountCode.CASH_PLATFORM_AVAILABLE, 6_650),
        debit(LedgerAccountCode.CASH_TAX_RESERVE_B2C, 600),
        debit(LedgerAccountCode.PSP_ACQUIRING_EXPENSE, 2_750),
        credit(LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY, 100_000),
        credit(LedgerAccountCode.BUYER_SERVICE_FEE_REVENUE, 10_000),
        source_id="payment-10-0",
        source_type="payment.captured",
    )
    refund = refund_principal_entry(1, amount_minor=100_000)
    balances = project([payment, tax_b2c_entry(amount_minor=600), refund])

    assert balances.by_code(LedgerAccountCode.CASH_REFUND_RESERVE) == 0
    assert (
        balances.by_code(LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY) == 0
    )
    assert (
        balances.by_code(LedgerAccountCode.BUYER_SERVICE_FEE_REVENUE) == 10_000
    )
    assert balances.by_code(LedgerAccountCode.CASH_PLATFORM_AVAILABLE) == 6_650
    assert balances.by_code(LedgerAccountCode.CASH_TAX_RESERVE_B2C) == 600
    assert balances.by_code(LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE) == 0
    assert balances.by_code(LedgerAccountCode.CASH_ORGANIZER_PAYOUT_READY) == 0


def test_full_reversal_returns_projection_to_zero() -> None:
    payment = payment_captured_7_3_entry()
    tax = tax_b2c_entry()
    payment_reversal = JournalEntry.create_reversal(
        original=payment.to_projection(),
        reversal_entry_id=entry_id(),
        idempotency_key=idempotency_key(),
        occurred_at=LATER,
        posted_at=LATER,
        source_ref=source_ref("ledger.reversal", "payment-reversal"),
        description="payment full reversal",
        line_ids=line_ids(len(payment.lines)),
    )
    tax_reversal = JournalEntry.create_reversal(
        original=tax.to_projection(),
        reversal_entry_id=entry_id(),
        idempotency_key=idempotency_key(),
        occurred_at=LATER,
        posted_at=LATER,
        source_ref=source_ref("ledger.reversal", "tax-reversal"),
        description="tax full reversal",
        line_ids=line_ids(len(tax.lines)),
    )

    balances = project([payment, tax, payment_reversal, tax_reversal])

    for amount in balances.balances.values():
        assert amount == 0


def test_cross_event_offset_uses_organizer_position() -> None:
    event_a_advance = entry_from_lines(
        debit(
            LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
            20_000,
            dims=dimensions(event="event-a"),
        ),
        credit(
            LedgerAccountCode.CASH_PLATFORM_AVAILABLE,
            20_000,
            dims=dimensions(event="event-a"),
        ),
        source_id="event-a-advance",
        source_type="organizer.advance_paid",
        event="event-a",
    )
    event_b_payable = entry_from_lines(
        debit(
            LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
            100_000,
            dims=dimensions(event="event-b"),
        ),
        credit(
            LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
            100_000,
            dims=dimensions(event="event-b"),
        ),
        source_id="event-b-clearance",
        source_type="event.cleared",
        event="event-b",
    )
    offset = entry_from_lines(
        debit(
            LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
            20_000,
            dims=dimensions(event="event-b"),
        ),
        credit(
            LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
            20_000,
            dims=dimensions(event="event-a"),
        ),
        source_id="cross-event-offset",
        source_type="organizer.cross_event_offset",
        event="event-b",
    )

    balances = project([event_a_advance, event_b_payable, offset])

    assert (
        balances.by_code_and_event(
            LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
            "event-a",
        )
        == 0
    )
    assert (
        balances.by_code_and_event(
            LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
            "event-b",
        )
        == 80_000
    )
    assert (
        balances.organizer_total(LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE)
        == 80_000
    )


def test_partial_cross_event_offset_keeps_receivable() -> None:
    event_a_advance = entry_from_lines(
        debit(
            LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
            120_000,
            dims=dimensions(event="event-a"),
        ),
        credit(
            LedgerAccountCode.CASH_PLATFORM_AVAILABLE,
            120_000,
            dims=dimensions(event="event-a"),
        ),
        source_id="event-a-large-advance",
        source_type="organizer.advance_paid",
        event="event-a",
    )
    event_b_payable = entry_from_lines(
        debit(
            LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
            100_000,
            dims=dimensions(event="event-b"),
        ),
        credit(
            LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
            100_000,
            dims=dimensions(event="event-b"),
        ),
        source_id="event-b-small-clearance",
        source_type="event.cleared",
        event="event-b",
    )
    offset = entry_from_lines(
        debit(
            LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
            100_000,
            dims=dimensions(event="event-b"),
        ),
        credit(
            LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
            100_000,
            dims=dimensions(event="event-a"),
        ),
        source_id="partial-cross-event-offset",
        source_type="organizer.cross_event_offset",
        event="event-b",
    )

    balances = project([event_a_advance, event_b_payable, offset])

    assert (
        balances.by_code_and_event(
            LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
            "event-a",
        )
        == 20_000
    )
    assert (
        balances.by_code_and_event(
            LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
            "event-b",
        )
        == 0
    )
    assert (
        balances.organizer_total(
            LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
        )
        == 20_000
    )


def test_zero_buyer_fee_split_makes_platform_available_negative() -> None:
    unsafe_entry = entry_from_lines(
        debit(LedgerAccountCode.CASH_REFUND_RESERVE, 1_000_000),
        debit(LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING, 6_000),
        debit(LedgerAccountCode.PSP_ACQUIRING_EXPENSE, 25_000),
        credit(LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY, 1_000_000),
        credit(LedgerAccountCode.CASH_PLATFORM_AVAILABLE, 31_000),
        source_id="unsafe-zero-buyer-fee",
        source_type="settlement.unsafe_fee_split",
    )

    balances = project([unsafe_entry])

    assert (
        balances.by_code(LedgerAccountCode.CASH_PLATFORM_AVAILABLE) == -31_000
    )
