from __future__ import annotations

from dataclasses import dataclass
from string import ascii_letters, digits

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from scenium.contexts.ledger.domain.aggregates import JournalEntry
from scenium.contexts.ledger.domain.entities import LedgerLine
from scenium.contexts.ledger.domain.errors import (
    JournalEntryUnbalancedError,
    LedgerEntryLineIdsNotUniqueError,
)
from scenium.contexts.ledger.domain.value_objects import (
    LedgerAccountCode,
    LedgerDimensionRef,
    LedgerDimensions,
    LedgerDirection,
)
from tests.ledger.unit.helpers import (
    LATER,
    NOW,
    credit,
    debit,
    entry_id,
    idempotency_key,
    line_id,
    make_entry,
    project,
    source_ref,
)

_MAX_EXAMPLES = 75
_MAX_AMOUNT_MINOR = 1_000_000
_REF_ALPHABET = ascii_letters + digits + "-_"
_MEMO_ALPHABET = _REF_ALPHABET + " "


@dataclass(frozen=True, slots=True)
class BalancedPairSpec:
    amount_minor: int
    debit_code: LedgerAccountCode
    credit_code: LedgerAccountCode
    dimensions: LedgerDimensions
    memo: str | None


def _optional_ref() -> st.SearchStrategy[LedgerDimensionRef | None]:
    return st.one_of(
        st.none(),
        st.text(_REF_ALPHABET, min_size=1, max_size=20).map(
            LedgerDimensionRef,
        ),
    )


@st.composite
def ledger_dimensions(
    draw: st.DrawFn,
) -> LedgerDimensions:
    return LedgerDimensions(
        organizer_ref=draw(_optional_ref()),
        event_ref=draw(_optional_ref()),
        session_ref=draw(_optional_ref()),
        order_ref=draw(_optional_ref()),
        payment_ref=draw(_optional_ref()),
        refund_ref=draw(_optional_ref()),
    )


@st.composite
def memo_values(draw: st.DrawFn) -> str | None:
    return draw(
        st.one_of(
            st.none(),
            st.text(_MEMO_ALPHABET, min_size=0, max_size=30),
        ),
    )


@st.composite
def balanced_pair_specs(
    draw: st.DrawFn,
) -> BalancedPairSpec:
    return BalancedPairSpec(
        amount_minor=draw(st.integers(1, _MAX_AMOUNT_MINOR)),
        debit_code=draw(st.sampled_from(tuple(LedgerAccountCode))),
        credit_code=draw(st.sampled_from(tuple(LedgerAccountCode))),
        dimensions=draw(ledger_dimensions()),
        memo=draw(memo_values()),
    )


@st.composite
def balanced_entry_specs(
    draw: st.DrawFn,
) -> tuple[BalancedPairSpec, ...]:
    return tuple(
        draw(
            st.lists(
                balanced_pair_specs(),
                min_size=1,
                max_size=5,
            ),
        ),
    )


def _lines_from_specs(
    specs: tuple[BalancedPairSpec, ...],
) -> tuple[LedgerLine, ...]:
    debit_lines = tuple(
        debit(
            spec.debit_code,
            spec.amount_minor,
            dims=spec.dimensions,
            memo=spec.memo,
        )
        for spec in specs
    )
    credit_lines = tuple(
        credit(
            spec.credit_code,
            spec.amount_minor,
            dims=spec.dimensions,
            memo=spec.memo,
        )
        for spec in specs
    )
    return debit_lines + credit_lines


@given(specs=balanced_entry_specs())
@settings(max_examples=_MAX_EXAMPLES, deadline=None)
def test_generated_balanced_entries_are_accepted(
    specs: tuple[BalancedPairSpec, ...],
) -> None:
    entry = make_entry(_lines_from_specs(specs))

    debit_total = sum(
        line.amount.amount_minor
        for line in entry.lines
        if line.direction == LedgerDirection.DEBIT
    )
    credit_total = sum(
        line.amount.amount_minor
        for line in entry.lines
        if line.direction == LedgerDirection.CREDIT
    )

    assert debit_total == credit_total
    assert len({line.line_id for line in entry.lines}) == len(entry.lines)


@given(
    debit_amount=st.integers(1, _MAX_AMOUNT_MINOR),
    delta=st.integers(1, 10_000),
)
@settings(max_examples=_MAX_EXAMPLES, deadline=None)
def test_generated_unbalanced_entries_are_rejected(
    debit_amount: int,
    delta: int,
) -> None:
    lines = (
        debit(LedgerAccountCode.CASH_REFUND_RESERVE, debit_amount),
        credit(
            LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
            debit_amount + delta,
        ),
    )

    with pytest.raises(JournalEntryUnbalancedError):
        make_entry(lines)


@given(specs=balanced_entry_specs())
@settings(max_examples=_MAX_EXAMPLES, deadline=None)
def test_generated_reversal_neutralizes_original_balances(
    specs: tuple[BalancedPairSpec, ...],
) -> None:
    original = make_entry(_lines_from_specs(specs))
    reversal_line_ids = tuple(line_id() for _ in original.lines)

    reversal = JournalEntry.create_reversal(
        original=original.to_projection(),
        reversal_entry_id=entry_id(),
        idempotency_key=idempotency_key(),
        occurred_at=NOW,
        posted_at=LATER,
        source_ref=source_ref("ledger.reversal", "reversal-1"),
        description=" reverse entry ",
        line_ids=reversal_line_ids,
    )

    balances = project((original, reversal)).balances

    assert all(balance == 0 for balance in balances.values())
    assert reversal.reversal_of_entry_id == original.entry_id
    assert tuple(line.line_id for line in reversal.lines) == reversal_line_ids
    assert not {line.line_id for line in original.lines}.intersection(
        reversal_line_ids,
    )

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


@given(specs=balanced_entry_specs())
@settings(max_examples=_MAX_EXAMPLES, deadline=None)
def test_generated_entries_reject_duplicate_line_ids(
    specs: tuple[BalancedPairSpec, ...],
) -> None:
    shared_line_id = line_id()
    lines = _lines_from_specs(specs)
    duplicated_lines = tuple(
        LedgerLine(
            line_id=shared_line_id,
            account_ref=line.account_ref,
            direction=line.direction,
            amount=line.amount,
            dimensions=line.dimensions,
            memo=line.memo,
        )
        for line in lines
    )

    with pytest.raises(LedgerEntryLineIdsNotUniqueError):
        make_entry(duplicated_lines)
