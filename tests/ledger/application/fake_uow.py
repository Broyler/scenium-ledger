from __future__ import annotations

from typing import TYPE_CHECKING, Self

from scenium.contexts.ledger.application.ports import LedgerUnitOfWork

from .fake_journal_entry_repository import FakeJournalEntryRepository
from .fake_outbox import FakeEventOutbox

if TYPE_CHECKING:
    from collections.abc import Iterable
    from types import TracebackType

    from scenium.contexts.ledger.domain.aggregates import JournalEntry
    from scenium.contexts.ledger.domain.primitives import JournalEntryId
    from scenium.shared.domain.events import DomainEvent
    from scenium.shared.domain.value_objects import SHA256Fingerprint


class FakeLedgerUnitOfWork(LedgerUnitOfWork):
    """Fake UoW with rollback snapshots for ledger application tests."""

    def __init__(
        self,
        entries: FakeJournalEntryRepository | None = None,
        outbox: FakeEventOutbox | None = None,
    ) -> None:
        self._entries = entries or FakeJournalEntryRepository()
        self._outbox = outbox or FakeEventOutbox()
        self.committed = False
        self.rolled_back = False
        self.entered = False
        self.commit_count = 0
        self.rollback_count = 0
        self.collect_events_count = 0
        self._pending_events: list[DomainEvent] = []
        self._entries_snapshot: dict[JournalEntryId, JournalEntry] = {}
        self._fingerprints_snapshot: dict[
            JournalEntryId,
            SHA256Fingerprint,
        ] = {}
        self._add_count_snapshot = 0

    @property
    def entries(self) -> FakeJournalEntryRepository:
        """Возвращает fake repository текущего UoW."""
        return self._entries

    @property
    def outbox(self) -> FakeEventOutbox:
        """Возвращает fake outbox текущего UoW."""
        return self._outbox

    async def __aenter__(self) -> Self:
        self.entered = True
        self.committed = False
        self.rolled_back = False
        self._pending_events = []
        self._entries_snapshot = {
            entry_id: self.entries.clone(entry)
            for entry_id, entry in self.entries.entries.items()
        }
        self._fingerprints_snapshot = dict(self.entries.fingerprints)
        self._add_count_snapshot = self.entries.add_count
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if not self.committed and not self.rolled_back:
            await self.rollback()
        self.entered = False

    async def commit(self) -> None:
        if not self.entered:
            raise RuntimeError("Cannot commit outside UoW context.")
        if self.rolled_back:
            raise RuntimeError("Cannot commit rolled back UoW.")
        self.outbox.add_many(self._pending_events)
        self._pending_events = []
        self.committed = True
        self.commit_count += 1

    async def rollback(self) -> None:
        if not self.entered:
            raise RuntimeError("Cannot rollback outside UoW context.")
        if self.committed:
            raise RuntimeError("Cannot rollback committed UoW.")
        self._pending_events = []
        self.entries.entries = {
            entry_id: self.entries.clone(entry)
            for entry_id, entry in self._entries_snapshot.items()
        }
        self.entries.fingerprints = dict(self._fingerprints_snapshot)
        self.entries.add_count = self._add_count_snapshot
        self.rolled_back = True
        self.rollback_count += 1

    async def collect_events(self, events: Iterable[DomainEvent]) -> None:
        if not self.entered:
            raise RuntimeError("Cannot collect events outside UoW context.")
        self._pending_events.extend(events)
        self.collect_events_count += 1
