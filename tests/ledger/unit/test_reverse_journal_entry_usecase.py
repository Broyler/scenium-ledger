from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

import pytest

from scenium.contexts.ledger.application.dto import ReverseJournalEntryCommand
from scenium.contexts.ledger.application.errors import (
    LedgerEntryIdempotencyConflictError,
    LedgerEntryNotFoundError,
    LedgerReverseEntryAlreadyExistsError,
)
from scenium.contexts.ledger.application.usecases import (
    reverse_journal_entry as reverse_uc,
)
from scenium.contexts.ledger.domain.errors import (
    JournalEntryReversalOfReversalError,
)
from scenium.contexts.ledger.domain.events import (
    JournalEntryPosted,
    JournalEntryReversed,
)
from scenium.contexts.ledger.domain.primitives import LedgerIdempotencyKey
from scenium.contexts.ledger.domain.value_objects import LedgerDirection
from scenium.shared.domain.value_objects import SHA256Fingerprint
from tests.ledger.application.fake_journal_entry_repository import (
    FakeLedgerUniqueConstraintError,
)
from tests.ledger.application.fake_uow import FakeLedgerUnitOfWork
from tests.ledger.unit.helpers import (
    LATER,
    NOW,
    balanced_entry_lines,
    entry_id,
    make_entry,
    source_ref,
)

# ruff: noqa: PLR2004

if TYPE_CHECKING:
    from datetime import datetime

    from scenium.contexts.ledger.domain.aggregates import JournalEntry
    from scenium.contexts.ledger.domain.dto import JournalEntryProjection


class FixedClock:
    def __init__(self, now: datetime = LATER) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now


def key() -> LedgerIdempotencyKey:
    return LedgerIdempotencyKey(uuid4())


def reverse_command(
    original: JournalEntryProjection,
    *,
    idempotency_key: LedgerIdempotencyKey | None = None,
    source_id: str = "reversal-1",
    occurred_at: datetime = NOW,
    description: str | None = " reversal ",
) -> ReverseJournalEntryCommand:
    return ReverseJournalEntryCommand(
        original_entry_id=original.entry_id,
        source_ref=source_ref("ledger.reversal", source_id),
        idempotency_key=idempotency_key or key(),
        occurred_at=occurred_at,
        description=description,
    )


async def seed_original(
    uow: FakeLedgerUnitOfWork,
    *,
    original: JournalEntry | None = None,
) -> JournalEntryProjection:
    entry = original or make_entry(
        (*balanced_entry_lines(1000),),
    )
    await uow.entries.add(entry, key_fingerprint())
    entry.pull_events()
    return entry.to_projection()


def key_fingerprint() -> SHA256Fingerprint:
    return SHA256Fingerprint("0" * 64)


async def reverse(
    uow: FakeLedgerUnitOfWork,
    command: ReverseJournalEntryCommand,
) -> JournalEntryProjection:
    return await reverse_uc.ReverseJournalEntryUseCase(uow, FixedClock())(
        command,
    )


@pytest.mark.asyncio
async def test_reverse_happy_path_commits_and_writes_outbox() -> None:
    uow = FakeLedgerUnitOfWork()
    original = await seed_original(uow)
    command = reverse_command(original)

    projection = await reverse(uow, command)

    assert projection.entry_id != original.entry_id
    assert projection.reversal_of_entry_id == original.entry_id
    assert projection.idempotency_key == command.idempotency_key
    assert projection.source_ref == command.source_ref
    assert projection.occurred_at == NOW
    assert projection.posted_at == LATER
    assert projection.description == "reversal"
    assert len(projection.lines) == len(original.lines)

    for original_line, reversal_line in zip(
        original.lines,
        projection.lines,
        strict=True,
    ):
        assert reversal_line.line_id != original_line.line_id
        assert reversal_line.account_ref == original_line.account_ref
        assert reversal_line.amount == original_line.amount
        assert reversal_line.dimensions == original_line.dimensions
        assert reversal_line.direction == LedgerDirection.switch(
            original_line.direction,
        )

    assert len(uow.entries.entries) == 2
    assert len(uow.entries.fingerprints) == 2
    assert uow.entries.get_required_count == 1
    assert uow.entries.exists_reversal_for_count >= 1
    assert uow.collect_events_count == 1
    assert uow.commit_count == 1
    assert uow.rollback_count == 0
    assert len(uow.outbox.events) == 1
    assert isinstance(uow.outbox.events[0], JournalEntryReversed)


@pytest.mark.asyncio
async def test_idempotent_retry_same_reverse_returns_existing_entry() -> None:
    uow = FakeLedgerUnitOfWork()
    original = await seed_original(uow)
    idem_key = key()
    command = reverse_command(original, idempotency_key=idem_key)
    first = await reverse(uow, command)
    state_after_first = (
        len(uow.entries.entries),
        len(uow.outbox.events),
        uow.commit_count,
    )

    second = await reverse(uow, command)

    assert second == first
    assert (
        len(uow.entries.entries),
        len(uow.outbox.events),
        uow.commit_count,
    ) == state_after_first
    assert uow.entries.get_required_count == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_same_key_different_original_is_conflict() -> None:
    uow = FakeLedgerUnitOfWork()
    original_1 = await seed_original(uow)
    original_2 = await seed_original(
        uow,
        original=make_entry(
            (*balanced_entry_lines(2000),),
            journal_entry_id=entry_id(),
        ),
    )
    idem_key = key()
    await reverse(uow, reverse_command(original_1, idempotency_key=idem_key))

    with pytest.raises(LedgerEntryIdempotencyConflictError):
        await reverse(
            uow,
            reverse_command(original_2, idempotency_key=idem_key),
        )

    assert len(uow.entries.entries) == 3
    assert len(uow.outbox.events) == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_same_key_different_source_is_conflict() -> None:
    uow = FakeLedgerUnitOfWork()
    original = await seed_original(uow)
    idem_key = key()
    await reverse(
        uow,
        reverse_command(original, idempotency_key=idem_key, source_id="r1"),
    )

    with pytest.raises(LedgerEntryIdempotencyConflictError):
        await reverse(
            uow,
            reverse_command(
                original,
                idempotency_key=idem_key,
                source_id="r2",
            ),
        )

    assert len(uow.entries.entries) == 2
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_same_key_description_whitespace_is_same_request() -> None:
    uow = FakeLedgerUnitOfWork()
    original = await seed_original(uow)
    idem_key = key()
    first = await reverse(
        uow,
        reverse_command(
            original,
            idempotency_key=idem_key,
            description=" reversal ",
        ),
    )

    second = await reverse(
        uow,
        reverse_command(
            original,
            idempotency_key=idem_key,
            description="reversal",
        ),
    )

    assert second == first
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_already_reversed_original_is_rejected() -> None:
    uow = FakeLedgerUnitOfWork()
    original = await seed_original(uow)
    await reverse(uow, reverse_command(original, source_id="r1"))

    with pytest.raises(LedgerReverseEntryAlreadyExistsError):
        await reverse(uow, reverse_command(original, source_id="r2"))

    assert len(uow.entries.entries) == 2
    assert len(uow.outbox.events) == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_missing_original_rolls_back_without_outbox() -> None:
    uow = FakeLedgerUnitOfWork()
    missing_original = make_entry().to_projection()

    with pytest.raises(LedgerEntryNotFoundError):
        await reverse(uow, reverse_command(missing_original))

    assert len(uow.entries.entries) == 0
    assert len(uow.outbox.events) == 0
    assert uow.commit_count == 0
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_reversal_of_reversal_is_domain_error() -> None:
    uow = FakeLedgerUnitOfWork()
    original = await seed_original(uow)
    reversal = await reverse(uow, reverse_command(original, source_id="r1"))

    with pytest.raises(JournalEntryReversalOfReversalError):
        await reverse(uow, reverse_command(reversal, source_id="r2"))

    assert len(uow.entries.entries) == 2
    assert len(uow.outbox.events) == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_repository_error_rolls_back_without_outbox() -> None:
    uow = FakeLedgerUnitOfWork()
    original = await seed_original(uow)
    uow.entries.raise_on_add = FakeLedgerUniqueConstraintError("duplicate")

    with pytest.raises(FakeLedgerUniqueConstraintError):
        await reverse(uow, reverse_command(original))

    assert len(uow.entries.entries) == 1
    assert len(uow.outbox.events) == 0
    assert uow.commit_count == 0
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_reverse_does_not_emit_posted_event() -> None:
    uow = FakeLedgerUnitOfWork()
    original = await seed_original(uow)

    await reverse(uow, reverse_command(original))

    assert len(uow.outbox.events) == 1
    assert not isinstance(uow.outbox.events[0], JournalEntryPosted)
    assert isinstance(uow.outbox.events[0], JournalEntryReversed)


@pytest.mark.asyncio
async def test_reversal_keeps_original_lines_unchanged() -> None:
    uow = FakeLedgerUnitOfWork()
    original_entry = make_entry(
        (*balanced_entry_lines(1000),),
    )
    original = await seed_original(uow, original=original_entry)
    before = original_entry.to_projection()

    await reverse(uow, reverse_command(original))

    assert original_entry.to_projection() == before
