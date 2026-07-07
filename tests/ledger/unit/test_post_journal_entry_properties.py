from __future__ import annotations

import asyncio
from dataclasses import dataclass
from string import ascii_letters, digits
from typing import TYPE_CHECKING
from uuid import uuid4

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from scenium.contexts.ledger.application.dto import (
    PostJournalEntryCommand,
    PostLedgerLineCommand,
)
from scenium.contexts.ledger.application.errors import (
    LedgerEntryIdempotencyConflictError,
)
from scenium.contexts.ledger.application.usecases.post_journal_entry import (
    PostJournalEntryUseCase,
)
from scenium.contexts.ledger.domain.primitives import LedgerIdempotencyKey
from scenium.contexts.ledger.domain.value_objects import (
    LedgerAccountCode,
    LedgerDimensionRef,
    LedgerDimensions,
    LedgerDirection,
)
from tests.ledger.application.fake_uow import FakeLedgerUnitOfWork
from tests.ledger.unit.helpers import (
    LATER,
    NOW,
    account_ref,
    money,
    source_ref,
)

if TYPE_CHECKING:
    from datetime import datetime

_MAX_EXAMPLES = 50
_MAX_AMOUNT_MINOR = 1_000_000
_REF_ALPHABET = ascii_letters + digits + "-_"
_MEMO_ALPHABET = _REF_ALPHABET + " "


class FixedClock:
    def __init__(self, now: datetime = LATER) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now


@dataclass(frozen=True, slots=True)
class LinePairCommandSpec:
    amount_minor: int
    debit_code: LedgerAccountCode
    credit_code: LedgerAccountCode
    dimensions: LedgerDimensions
    memo: str | None


def _key() -> LedgerIdempotencyKey:
    return LedgerIdempotencyKey(uuid4())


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
def line_pair_specs(
    draw: st.DrawFn,
) -> LinePairCommandSpec:
    return LinePairCommandSpec(
        amount_minor=draw(st.integers(1, _MAX_AMOUNT_MINOR)),
        debit_code=draw(st.sampled_from(tuple(LedgerAccountCode))),
        credit_code=draw(st.sampled_from(tuple(LedgerAccountCode))),
        dimensions=draw(ledger_dimensions()),
        memo=draw(memo_values()),
    )


@st.composite
def command_specs(
    draw: st.DrawFn,
) -> tuple[LinePairCommandSpec, ...]:
    return tuple(
        draw(
            st.lists(
                line_pair_specs(),
                min_size=1,
                max_size=5,
            ),
        ),
    )


def _command_from_specs(
    specs: tuple[LinePairCommandSpec, ...],
    *,
    idempotency_key: LedgerIdempotencyKey,
    description: str | None = " payment captured ",
) -> PostJournalEntryCommand:
    debit_lines = tuple(
        PostLedgerLineCommand(
            account_ref=account_ref(spec.debit_code),
            direction=LedgerDirection.DEBIT,
            amount=money(spec.amount_minor),
            dimensions=spec.dimensions,
            memo=spec.memo,
        )
        for spec in specs
    )
    credit_lines = tuple(
        PostLedgerLineCommand(
            account_ref=account_ref(spec.credit_code),
            direction=LedgerDirection.CREDIT,
            amount=money(spec.amount_minor),
            dimensions=spec.dimensions,
            memo=spec.memo,
        )
        for spec in specs
    )
    return PostJournalEntryCommand(
        source_ref=source_ref("payment.captured", "payment-1"),
        idempotency_key=idempotency_key,
        occurred_at=NOW,
        description=description,
        lines=debit_lines + credit_lines,
    )


async def _post(
    uow: FakeLedgerUnitOfWork,
    command: PostJournalEntryCommand,
) -> object:
    return await PostJournalEntryUseCase(uow, FixedClock())(command)


@given(specs=command_specs())
@settings(max_examples=_MAX_EXAMPLES, deadline=None)
def test_post_retry_same_generated_command_is_idempotent(
    specs: tuple[LinePairCommandSpec, ...],
) -> None:
    async def scenario() -> None:
        uow = FakeLedgerUnitOfWork()
        command = _command_from_specs(specs, idempotency_key=_key())

        first = await _post(uow, command)
        second = await _post(uow, command)

        assert second == first
        assert uow.entries.add_count == 1
        assert len(uow.entries.entries) == 1
        assert len(uow.outbox.events) == 1
        assert uow.commit_count == 1
        assert uow.rollback_count == 1

    asyncio.run(scenario())


@given(specs=command_specs())
@settings(max_examples=_MAX_EXAMPLES, deadline=None)
def test_post_retry_with_reordered_generated_lines_is_idempotent(
    specs: tuple[LinePairCommandSpec, ...],
) -> None:
    async def scenario() -> None:
        uow = FakeLedgerUnitOfWork()
        command = _command_from_specs(specs, idempotency_key=_key())
        reordered = PostJournalEntryCommand(
            source_ref=command.source_ref,
            idempotency_key=command.idempotency_key,
            occurred_at=command.occurred_at,
            description=command.description,
            lines=tuple(reversed(command.lines)),
        )

        first = await _post(uow, command)
        second = await _post(uow, reordered)

        assert second == first
        assert uow.entries.add_count == 1
        assert len(uow.outbox.events) == 1
        assert uow.rollback_count == 1

    asyncio.run(scenario())


@given(
    specs=command_specs(),
    delta=st.integers(1, 10_000),
)
@settings(max_examples=_MAX_EXAMPLES, deadline=None)
def test_post_retry_with_changed_generated_amount_conflicts(
    specs: tuple[LinePairCommandSpec, ...],
    delta: int,
) -> None:
    async def scenario() -> None:
        uow = FakeLedgerUnitOfWork()
        idem_key = _key()
        command = _command_from_specs(specs, idempotency_key=idem_key)
        changed_first_spec = LinePairCommandSpec(
            amount_minor=specs[0].amount_minor + delta,
            debit_code=specs[0].debit_code,
            credit_code=specs[0].credit_code,
            dimensions=specs[0].dimensions,
            memo=specs[0].memo,
        )
        changed = _command_from_specs(
            (changed_first_spec, *specs[1:]),
            idempotency_key=idem_key,
        )

        await _post(uow, command)

        with pytest.raises(LedgerEntryIdempotencyConflictError):
            await _post(uow, changed)

        assert uow.entries.add_count == 1
        assert len(uow.entries.entries) == 1
        assert len(uow.outbox.events) == 1
        assert uow.rollback_count == 1

    asyncio.run(scenario())


@given(
    specs=command_specs(),
    event_ref=st.text(_REF_ALPHABET, min_size=1, max_size=20),
)
@settings(max_examples=_MAX_EXAMPLES, deadline=None)
def test_post_retry_with_changed_event_dimension_conflicts(
    specs: tuple[LinePairCommandSpec, ...],
    event_ref: str,
) -> None:
    async def scenario() -> None:
        uow = FakeLedgerUnitOfWork()
        idem_key = _key()
        command = _command_from_specs(specs, idempotency_key=idem_key)
        changed_dimensions = LedgerDimensions(
            organizer_ref=specs[0].dimensions.organizer_ref,
            event_ref=LedgerDimensionRef(f"{event_ref}-changed"),
            session_ref=specs[0].dimensions.session_ref,
            order_ref=specs[0].dimensions.order_ref,
            payment_ref=specs[0].dimensions.payment_ref,
            refund_ref=specs[0].dimensions.refund_ref,
        )
        changed_first_spec = LinePairCommandSpec(
            amount_minor=specs[0].amount_minor,
            debit_code=specs[0].debit_code,
            credit_code=specs[0].credit_code,
            dimensions=changed_dimensions,
            memo=specs[0].memo,
        )
        changed = _command_from_specs(
            (changed_first_spec, *specs[1:]),
            idempotency_key=idem_key,
        )

        await _post(uow, command)

        with pytest.raises(LedgerEntryIdempotencyConflictError):
            await _post(uow, changed)

        assert uow.entries.add_count == 1
        assert len(uow.entries.entries) == 1
        assert len(uow.outbox.events) == 1
        assert uow.rollback_count == 1

    asyncio.run(scenario())
