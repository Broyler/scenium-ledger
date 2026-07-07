from __future__ import annotations

from typing import TYPE_CHECKING

from scenium.contexts.ledger.application.errors import (
    LedgerEntryNotFoundError,
)
from scenium.contexts.ledger.application.ports.journal_entry_repo import (
    IdempotentJournalEntry,
    JournalEntryRepository,
)
from scenium.contexts.ledger.domain.aggregates import JournalEntry
from scenium.contexts.ledger.domain.dto import RehydrateJournalEntryData

if TYPE_CHECKING:
    from scenium.contexts.ledger.domain.primitives import (
        JournalEntryId,
        LedgerIdempotencyKey,
    )
    from scenium.shared.domain.value_objects import SHA256Fingerprint


class FakeLedgerUniqueConstraintError(Exception):
    """Fake persistence unique constraint violation."""


class FakeJournalEntryRepository(JournalEntryRepository):
    """Strict in-memory journal repository for ledger application tests."""

    def __init__(self) -> None:
        self.entries: dict[JournalEntryId, JournalEntry] = {}
        self.fingerprints: dict[JournalEntryId, SHA256Fingerprint] = {}
        self.add_count = 0
        self.get_count = 0
        self.get_required_count = 0
        self.get_by_idempotency_key_count = 0
        self.exists_reversal_for_count = 0
        self.raise_on_add: Exception | None = None

    async def add(
        self,
        entry: JournalEntry,
        fingerprint: SHA256Fingerprint,
    ) -> None:
        self.add_count += 1
        if self.raise_on_add is not None:
            raise self.raise_on_add

        if entry.entry_id in self.entries:
            raise FakeLedgerUniqueConstraintError(entry.entry_id)

        if any(
            stored.idempotency_key == entry.idempotency_key
            for stored in self.entries.values()
        ):
            raise FakeLedgerUniqueConstraintError(entry.idempotency_key)

        if (
            entry.reversal_of_entry_id is not None
            and await self.exists_reversal_for(entry.reversal_of_entry_id)
        ):
            raise FakeLedgerUniqueConstraintError(entry.reversal_of_entry_id)

        self.entries[entry.entry_id] = self.clone(entry)
        self.fingerprints[entry.entry_id] = fingerprint

    async def get(self, entry_id: JournalEntryId) -> JournalEntry | None:
        self.get_count += 1
        entry = self.entries.get(entry_id)
        if entry is None:
            return None
        return self.clone(entry)

    async def get_required(self, entry_id: JournalEntryId) -> JournalEntry:
        self.get_required_count += 1
        entry = self.entries.get(entry_id)
        if entry is None:
            raise LedgerEntryNotFoundError(entry_id)
        return self.clone(entry)

    async def get_by_idempotency_key(
        self,
        idempotency_key: LedgerIdempotencyKey,
    ) -> IdempotentJournalEntry | None:
        self.get_by_idempotency_key_count += 1
        for entry_id, entry in self.entries.items():
            if entry.idempotency_key == idempotency_key:
                return IdempotentJournalEntry(
                    entry=self.clone(entry),
                    fingerprint=self.fingerprints[entry_id],
                )
        return None

    async def exists_reversal_for(self, entry_id: JournalEntryId) -> bool:
        self.exists_reversal_for_count += 1
        return any(
            entry.reversal_of_entry_id == entry_id
            for entry in self.entries.values()
        )

    async def get_reversal_entry_id(
        self,
        original_entry_id: JournalEntryId,
    ) -> JournalEntryId | None:
        for entry in self.entries.values():
            if entry.reversal_of_entry_id == original_entry_id:
                return entry.entry_id
        return None

    def clone(self, entry: JournalEntry) -> JournalEntry:
        projection = entry.to_projection()
        return JournalEntry.rehydrate(
            RehydrateJournalEntryData(
                entry_id=projection.entry_id,
                source_ref=projection.source_ref,
                idempotency_key=projection.idempotency_key,
                occurred_at=projection.occurred_at,
                posted_at=projection.posted_at,
                description=projection.description,
                lines=projection.lines,
                status=projection.status,
                reversal_of_entry_id=projection.reversal_of_entry_id,
            ),
        )
