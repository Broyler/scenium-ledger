from __future__ import annotations

import pytest

from scenium.contexts.ledger.application.errors import LedgerEntryNotFoundError
from scenium.contexts.ledger.application.usecases import (
    GetJournalEntryByIdempotencyKeyUseCase,
    GetJournalEntryUseCase,
    GetReversalForEntryUseCase,
)
from scenium.shared.domain.value_objects import SHA256Fingerprint
from tests.ledger.application.fake_uow import FakeLedgerUnitOfWork
from tests.ledger.unit.helpers import (
    LATER,
    NOW,
    entry_id,
    idempotency_key,
    line_id,
    make_entry,
    source_ref,
)


@pytest.mark.asyncio
async def test_get_journal_entry_returns_projection() -> None:
    entry = make_entry()
    uow = FakeLedgerUnitOfWork()
    uow.entries.entries[entry.entry_id] = entry

    projection = await GetJournalEntryUseCase(uow)(entry.entry_id)

    assert projection.entry_id == entry.entry_id
    assert projection.lines == entry.lines
    assert uow.entries.get_count == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_get_journal_entry_missing_raises_application_error() -> None:
    uow = FakeLedgerUnitOfWork()
    missing_id = entry_id()

    with pytest.raises(LedgerEntryNotFoundError):
        await GetJournalEntryUseCase(uow)(missing_id)

    assert uow.entries.get_count == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_get_journal_entry_by_idempotency_key_returns_projection() -> (
    None
):
    entry = make_entry()
    uow = FakeLedgerUnitOfWork()
    uow.entries.entries[entry.entry_id] = entry
    uow.entries.fingerprints[entry.entry_id] = SHA256Fingerprint("0" * 64)

    projection = await GetJournalEntryByIdempotencyKeyUseCase(uow)(
        entry.idempotency_key,
    )

    assert projection is not None
    assert projection.entry_id == entry.entry_id
    assert uow.entries.get_by_idempotency_key_count == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_get_journal_entry_by_idempotency_key_returns_none() -> None:
    uow = FakeLedgerUnitOfWork()

    projection = await GetJournalEntryByIdempotencyKeyUseCase(uow)(
        idempotency_key(),
    )

    assert projection is None
    assert uow.entries.get_by_idempotency_key_count == 1
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_get_reversal_for_entry_returns_none_when_not_reversed() -> None:
    original = make_entry()
    uow = FakeLedgerUnitOfWork()
    uow.entries.entries[original.entry_id] = original

    projection = await GetReversalForEntryUseCase(uow)(original.entry_id)

    assert projection is None
    assert uow.entries.get_required_count == 0
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_get_reversal_for_entry_returns_reversal_projection() -> None:
    original = make_entry()
    reversal = type(original).create_reversal(
        original=original.to_projection(),
        reversal_entry_id=entry_id(),
        idempotency_key=idempotency_key(),
        occurred_at=NOW,
        posted_at=LATER,
        source_ref=source_ref("ledger.reversal", "reversal-1"),
        description="reverse",
        line_ids=tuple(line_id() for _ in original.lines),
    )
    uow = FakeLedgerUnitOfWork()
    uow.entries.entries[original.entry_id] = original
    uow.entries.entries[reversal.entry_id] = reversal

    projection = await GetReversalForEntryUseCase(uow)(original.entry_id)

    assert projection is not None
    assert projection.entry_id == reversal.entry_id
    assert projection.reversal_of_entry_id == original.entry_id
    assert uow.entries.get_required_count == 1
    assert uow.rollback_count == 1
