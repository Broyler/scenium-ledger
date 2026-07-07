from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import uuid4

import pytest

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
from scenium.contexts.ledger.domain.errors import JournalEntryUnbalancedError
from scenium.contexts.ledger.domain.events import JournalEntryPosted
from scenium.contexts.ledger.domain.primitives import LedgerIdempotencyKey
from scenium.contexts.ledger.domain.value_objects import (
    LedgerAccountCode,
    LedgerDirection,
)
from tests.ledger.application.fake_journal_entry_repository import (
    FakeLedgerUniqueConstraintError,
)
from tests.ledger.application.fake_uow import FakeLedgerUnitOfWork
from tests.ledger.unit.helpers import (
    LATER,
    NOW,
    account_ref,
    dimensions,
    money,
    source_ref,
)

if TYPE_CHECKING:
    from scenium.contexts.ledger.domain.dto import JournalEntryProjection


class FixedClock:
    def __init__(self, now: datetime = LATER) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now


def key() -> LedgerIdempotencyKey:
    return LedgerIdempotencyKey(uuid4())


def command(
    *,
    idempotency_key: LedgerIdempotencyKey | None = None,
    amount_minor: int = 1000,
    event_ref: str = "event-1",
    memo: str | None = "principal",
    lines: tuple[PostLedgerLineCommand, ...] | None = None,
) -> PostJournalEntryCommand:
    dims = dimensions(event=event_ref)
    return PostJournalEntryCommand(
        source_ref=source_ref("payment.captured", "payment-1"),
        idempotency_key=idempotency_key or key(),
        occurred_at=NOW,
        description=" payment captured ",
        lines=lines
        or (
            PostLedgerLineCommand(
                account_ref=account_ref(
                    LedgerAccountCode.CASH_REFUND_RESERVE,
                ),
                direction=LedgerDirection.DEBIT,
                amount=money(amount_minor),
                dimensions=dims,
                memo=memo,
            ),
            PostLedgerLineCommand(
                account_ref=account_ref(
                    LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
                ),
                direction=LedgerDirection.CREDIT,
                amount=money(amount_minor),
                dimensions=dims,
                memo=memo,
            ),
        ),
    )


async def post(
    uow: FakeLedgerUnitOfWork,
    command_: PostJournalEntryCommand,
) -> JournalEntryProjection:
    return await PostJournalEntryUseCase(uow, FixedClock())(command_)


@pytest.mark.asyncio
async def test_post_happy_path_commits_and_writes_outbox() -> None:
    uow = FakeLedgerUnitOfWork()
    command_ = command(amount_minor=1100)

    projection = await PostJournalEntryUseCase(uow, FixedClock())(command_)

    assert projection.idempotency_key == command_.idempotency_key
    assert projection.source_ref == command_.source_ref
    assert projection.occurred_at == NOW
    assert projection.posted_at == LATER
    assert projection.description == "payment captured"
    assert len(projection.lines) == len(command_.lines)
    assert projection.lines[0].line_id != projection.lines[1].line_id
    assert projection.lines[0].amount == money(1100)
    assert projection.lines[0].dimensions.event_ref is not None
    assert projection.lines[0].dimensions.event_ref.value == "event-1"

    assert uow.entries.add_count == 1
    assert len(uow.entries.entries) == 1
    assert len(uow.entries.fingerprints) == 1
    assert uow.collect_events_count == 1
    assert uow.commit_count == 1
    assert uow.rollback_count == 0
    assert len(uow.outbox.events) == 1
    assert isinstance(uow.outbox.events[0], JournalEntryPosted)


@pytest.mark.asyncio
async def test_idempotent_retry_same_command_returns_existing_entry() -> None:
    uow = FakeLedgerUnitOfWork()
    idem_key = key()
    command_ = command(idempotency_key=idem_key)
    first = await PostJournalEntryUseCase(uow, FixedClock())(command_)
    uow_after_first = (
        uow.entries.add_count,
        len(uow.outbox.events),
        uow.commit_count,
    )

    second = await PostJournalEntryUseCase(uow, FixedClock())(command_)

    assert second == first
    assert (
        uow.entries.add_count,
        len(uow.outbox.events),
        uow.commit_count,
    ) == uow_after_first
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_same_key_different_amount_is_idempotency_conflict() -> None:
    uow = FakeLedgerUnitOfWork()
    idem_key = key()
    await post(uow, command(idempotency_key=idem_key, amount_minor=1000))

    with pytest.raises(LedgerEntryIdempotencyConflictError):
        await post(uow, command(idempotency_key=idem_key, amount_minor=1001))

    assert len(uow.entries.entries) == 1
    assert len(uow.outbox.events) == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_same_key_different_event_ref_is_idempotency_conflict() -> None:
    uow = FakeLedgerUnitOfWork()
    idem_key = key()
    await post(uow, command(idempotency_key=idem_key, event_ref="event-1"))

    with pytest.raises(LedgerEntryIdempotencyConflictError):
        await post(uow, command(idempotency_key=idem_key, event_ref="event-2"))

    assert len(uow.entries.entries) == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_same_key_different_memo_is_idempotency_conflict() -> None:
    uow = FakeLedgerUnitOfWork()
    idem_key = key()
    await post(uow, command(idempotency_key=idem_key, memo="principal"))

    with pytest.raises(LedgerEntryIdempotencyConflictError):
        await post(uow, command(idempotency_key=idem_key, memo="changed"))

    assert len(uow.entries.entries) == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_line_order_does_not_change_idempotency_fingerprint() -> None:
    uow = FakeLedgerUnitOfWork()
    idem_key = key()
    original = command(idempotency_key=idem_key)
    reversed_line_order = PostJournalEntryCommand(
        source_ref=original.source_ref,
        idempotency_key=original.idempotency_key,
        occurred_at=original.occurred_at,
        description=original.description,
        lines=tuple(reversed(original.lines)),
    )

    first = await post(uow, original)
    second = await post(uow, reversed_line_order)

    assert second == first
    assert uow.entries.add_count == 1
    assert len(uow.outbox.events) == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_generated_line_ids_do_not_affect_idempotency() -> None:
    uow = FakeLedgerUnitOfWork()
    idem_key = key()
    first = await post(uow, command(idempotency_key=idem_key))
    second = await post(uow, command(idempotency_key=idem_key))

    assert second == first
    assert tuple(line.line_id for line in second.lines) == tuple(
        line.line_id for line in first.lines
    )
    assert uow.entries.add_count == 1


@pytest.mark.asyncio
async def test_domain_error_rolls_back_and_does_not_write_outbox() -> None:
    uow = FakeLedgerUnitOfWork()
    bad_command = command(amount_minor=1000)
    bad_lines = (
        bad_command.lines[0],
        PostLedgerLineCommand(
            account_ref=bad_command.lines[1].account_ref,
            direction=bad_command.lines[1].direction,
            amount=money(999),
            dimensions=bad_command.lines[1].dimensions,
            memo=bad_command.lines[1].memo,
        ),
    )

    with pytest.raises(JournalEntryUnbalancedError):
        await post(
            uow,
            PostJournalEntryCommand(
                source_ref=bad_command.source_ref,
                idempotency_key=bad_command.idempotency_key,
                occurred_at=bad_command.occurred_at,
                description=bad_command.description,
                lines=bad_lines,
            ),
        )

    assert len(uow.entries.entries) == 0
    assert len(uow.outbox.events) == 0
    assert uow.commit_count == 0
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_repository_error_rolls_back_pending_state() -> None:
    uow = FakeLedgerUnitOfWork()
    uow.entries.raise_on_add = FakeLedgerUniqueConstraintError("duplicate")

    with pytest.raises(FakeLedgerUniqueConstraintError):
        await post(uow, command())

    assert len(uow.entries.entries) == 0
    assert len(uow.entries.fingerprints) == 0
    assert len(uow.outbox.events) == 0
    assert uow.commit_count == 0
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_command_occurred_at_is_not_replaced_by_clock_time() -> None:
    uow = FakeLedgerUnitOfWork()
    occurred_at = datetime(2025, 12, 31, 22, 0, tzinfo=UTC)
    command_ = command()
    command_ = PostJournalEntryCommand(
        source_ref=command_.source_ref,
        idempotency_key=command_.idempotency_key,
        occurred_at=occurred_at,
        description=command_.description,
        lines=command_.lines,
    )

    projection = await PostJournalEntryUseCase(uow, FixedClock(LATER))(
        command_,
    )

    assert projection.occurred_at == occurred_at
    assert projection.posted_at == LATER
