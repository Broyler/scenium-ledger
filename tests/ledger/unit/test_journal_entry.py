from __future__ import annotations

import pytest

from scenium.contexts.ledger.domain.aggregates.journal_entry import (
    JournalEntry,
)
from scenium.contexts.ledger.domain.errors import (
    JournalEntryCurrencyMismatchError,
    JournalEntryDatetimeNotTzAwareError,
    JournalEntryLinesTooFewError,
    JournalEntryMissingCreditError,
    JournalEntryMissingDebitError,
    JournalEntryPostedBeforeOccurredError,
    JournalEntryReversalOfReversalError,
    JournalEntryReversalSelfReferenceError,
    JournalEntryUnbalancedError,
    LedgerEntryLineIdsNotUniqueError,
    LedgerReversalLineIdsCountMismatchError,
)
from scenium.contexts.ledger.domain.events import (
    JournalEntryPosted,
    JournalEntryReversed,
)
from scenium.contexts.ledger.domain.value_objects import (
    JournalEntryStatus,
    LedgerAccountCode,
    LedgerDirection,
)
from tests.ledger.unit.helpers import (
    EARLIER,
    LATER,
    NAIVE_NOW,
    NOW,
    USD,
    balanced_entry_lines,
    create_entry_data,
    credit,
    debit,
    entry_id,
    event_types,
    idempotency_key,
    line_id,
    line_ids,
    make_entry,
    rehydrate_entry,
    rehydrate_entry_data,
    source_ref,
)


def test_direct_init_is_forbidden() -> None:
    with pytest.raises(TypeError):
        JournalEntry()


def test_create_posts_entry_and_records_event() -> None:
    journal_entry_id = entry_id()
    key = idempotency_key()
    source = source_ref("payment.captured", "payment-42")
    lines = balanced_entry_lines(110000)

    entry = JournalEntry.create(
        create_entry_data(
            lines,
            journal_entry_id=journal_entry_id,
            key=key,
            occurred_at=NOW,
            posted_at=LATER,
            source=source,
            description=" payment captured ",
        ),
    )

    assert entry.entry_id == journal_entry_id
    assert entry.source_ref == source
    assert entry.idempotency_key == key
    assert entry.occurred_at == NOW
    assert entry.posted_at == LATER
    assert entry.description == "payment captured"
    assert entry.lines == lines
    assert entry.status == JournalEntryStatus.POSTED
    assert entry.reversal_of_entry_id is None

    events = entry.pull_events()
    assert tuple(type(event) for event in events) == (JournalEntryPosted,)
    assert events[0].aggregate_id == journal_entry_id
    assert events[0].payload["source_ref"] == source
    assert entry.pull_events() == ()


def test_projection_matches_public_state() -> None:
    entry = make_entry()

    projection = entry.to_projection()

    assert projection.entry_id == entry.entry_id
    assert projection.source_ref == entry.source_ref
    assert projection.idempotency_key == entry.idempotency_key
    assert projection.occurred_at == entry.occurred_at
    assert projection.posted_at == entry.posted_at
    assert projection.description == entry.description
    assert projection.lines == entry.lines
    assert projection.status == entry.status
    assert projection.reversal_of_entry_id == entry.reversal_of_entry_id


def test_rehydrate_restores_state_and_does_not_emit_events() -> None:
    original_id = entry_id()
    reversed_id = entry_id()
    lines = balanced_entry_lines(5000)

    entry = rehydrate_entry(
        lines,
        journal_entry_id=reversed_id,
        reversal_of_entry_id=original_id,
        description=" reversal ",
    )

    assert entry.entry_id == reversed_id
    assert entry.reversal_of_entry_id == original_id
    assert entry.description == "reversal"
    assert entry.status == JournalEntryStatus.POSTED
    assert entry.pull_events() == ()


def test_create_rejects_naive_timestamps() -> None:
    with pytest.raises(JournalEntryDatetimeNotTzAwareError):
        make_entry(occurred_at=NAIVE_NOW)

    with pytest.raises(JournalEntryDatetimeNotTzAwareError):
        make_entry(posted_at=NAIVE_NOW)


def test_rehydrate_rejects_naive_timestamps() -> None:
    with pytest.raises(JournalEntryDatetimeNotTzAwareError):
        rehydrate_entry(occurred_at=NAIVE_NOW)

    with pytest.raises(JournalEntryDatetimeNotTzAwareError):
        rehydrate_entry(posted_at=NAIVE_NOW)


def test_rejects_posted_before_occurred() -> None:
    with pytest.raises(JournalEntryPostedBeforeOccurredError):
        make_entry(occurred_at=NOW, posted_at=EARLIER)

    with pytest.raises(JournalEntryPostedBeforeOccurredError):
        rehydrate_entry(occurred_at=NOW, posted_at=EARLIER)


@pytest.mark.parametrize("description", ["", "   ", None])
def test_empty_description_normalizes_to_none(
    description: str | None,
) -> None:
    assert make_entry(description=description).description is None
    assert rehydrate_entry(description=description).description is None


def test_rejects_less_than_two_lines() -> None:
    with pytest.raises(JournalEntryLinesTooFewError):
        make_entry(
            (debit(LedgerAccountCode.CASH_REFUND_RESERVE, 1000),),
        )


def test_rejects_missing_debit_or_credit() -> None:
    with pytest.raises(JournalEntryMissingCreditError):
        make_entry(
            (
                debit(LedgerAccountCode.CASH_REFUND_RESERVE, 1000),
                debit(LedgerAccountCode.CASH_PLATFORM_AVAILABLE, 1000),
            ),
        )

    with pytest.raises(JournalEntryMissingDebitError):
        make_entry(
            (
                credit(
                    LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
                    1000,
                ),
                credit(LedgerAccountCode.BUYER_SERVICE_FEE_REVENUE, 1000),
            ),
        )


def test_rejects_unbalanced_entry() -> None:
    with pytest.raises(JournalEntryUnbalancedError):
        make_entry(
            (
                debit(LedgerAccountCode.CASH_REFUND_RESERVE, 1000),
                credit(
                    LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
                    999,
                ),
            ),
        )


def test_rejects_currency_mismatch_inside_entry() -> None:
    with pytest.raises(JournalEntryCurrencyMismatchError):
        make_entry(
            (
                debit(LedgerAccountCode.CASH_REFUND_RESERVE, 1000),
                credit(
                    LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
                    1000,
                    currency=USD,
                ),
            ),
        )


def test_rejects_duplicate_line_ids_on_create_and_rehydrate() -> None:
    duplicate_id = line_id()
    lines = (
        debit(
            LedgerAccountCode.CASH_REFUND_RESERVE,
            1000,
            id_=duplicate_id,
        ),
        credit(
            LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
            1000,
            id_=duplicate_id,
        ),
    )

    with pytest.raises(LedgerEntryLineIdsNotUniqueError):
        JournalEntry.create(create_entry_data(lines))

    with pytest.raises(LedgerEntryLineIdsNotUniqueError):
        JournalEntry.rehydrate(rehydrate_entry_data(lines))


def test_rejects_self_reversal_on_rehydrate() -> None:
    original_id = entry_id()

    with pytest.raises(JournalEntryReversalSelfReferenceError):
        rehydrate_entry(
            journal_entry_id=original_id,
            reversal_of_entry_id=original_id,
        )


def test_reversal_posts_inverse_lines_and_keeps_original() -> None:
    original = make_entry(
        (
            debit(LedgerAccountCode.CASH_REFUND_RESERVE, 100000),
            debit(LedgerAccountCode.CASH_PLATFORM_AVAILABLE, 3725),
            debit(LedgerAccountCode.CASH_TAX_RESERVE_B2C, 420),
            debit(LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING, 180),
            debit(LedgerAccountCode.PSP_ACQUIRING_EXPENSE, 2675),
            credit(
                LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
                100000,
            ),
            credit(LedgerAccountCode.BUYER_SERVICE_FEE_REVENUE, 7000),
        ),
    )
    original_projection = original.to_projection()
    reversal_id = entry_id()
    ids = line_ids(len(original.lines))

    reversal = JournalEntry.create_reversal(
        original=original_projection,
        reversal_entry_id=reversal_id,
        idempotency_key=idempotency_key(),
        occurred_at=LATER,
        posted_at=LATER,
        source_ref=source_ref("ledger.reversal", "reversal-1"),
        description=" full reversal ",
        line_ids=ids,
    )

    assert reversal.entry_id == reversal_id
    assert reversal.status == JournalEntryStatus.POSTED
    assert reversal.reversal_of_entry_id == original.entry_id
    assert reversal.description == "full reversal"
    assert tuple(line.line_id for line in reversal.lines) == ids
    assert original.to_projection() == original_projection

    for original_line, reversal_line in zip(
        original.lines,
        reversal.lines,
        strict=True,
    ):
        assert reversal_line.account_ref == original_line.account_ref
        assert reversal_line.amount == original_line.amount
        assert reversal_line.dimensions == original_line.dimensions
        assert reversal_line.memo == original_line.memo
        assert reversal_line.direction == LedgerDirection.switch(
            original_line.direction,
        )

    assert event_types(reversal) == (JournalEntryReversed,)


def test_create_reversal_rejects_wrong_line_id_count() -> None:
    original = make_entry()

    with pytest.raises(LedgerReversalLineIdsCountMismatchError):
        JournalEntry.create_reversal(
            original=original.to_projection(),
            reversal_entry_id=entry_id(),
            idempotency_key=idempotency_key(),
            occurred_at=LATER,
            posted_at=LATER,
            source_ref=source_ref("ledger.reversal", "reversal-1"),
            description=None,
            line_ids=(line_id(),),
        )


def test_create_reversal_rejects_reversal_of_reversal() -> None:
    original = make_entry()
    reversal = JournalEntry.create_reversal(
        original=original.to_projection(),
        reversal_entry_id=entry_id(),
        idempotency_key=idempotency_key(),
        occurred_at=LATER,
        posted_at=LATER,
        source_ref=source_ref("ledger.reversal", "reversal-1"),
        description=None,
        line_ids=line_ids(len(original.lines)),
    )

    with pytest.raises(JournalEntryReversalOfReversalError):
        JournalEntry.create_reversal(
            original=reversal.to_projection(),
            reversal_entry_id=entry_id(),
            idempotency_key=idempotency_key(),
            occurred_at=LATER,
            posted_at=LATER,
            source_ref=source_ref("ledger.reversal", "reversal-2"),
            description=None,
            line_ids=line_ids(len(reversal.lines)),
        )


def test_journal_entry_status_has_only_posted() -> None:
    assert JournalEntryStatus.__members__ == {
        "POSTED": JournalEntryStatus.POSTED,
    }
