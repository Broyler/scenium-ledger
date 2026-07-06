# contexts/ledger/domain/events.py

from dataclasses import dataclass
from typing import ClassVar

from scenium.shared.domain.events import DomainEvent


@dataclass(frozen=True, slots=True)
class LedgerEvent(DomainEvent):
    """Базовый объект событий в ledger-журнале."""

    aggregate_type: ClassVar[str] = "ledger.journal_entry"


@dataclass(frozen=True, slots=True)
class JournalEntryPosted(LedgerEvent):
    """Outbox событие при новой записи в журнале."""

    event_type: ClassVar[str] = "ledger.journal_entry.posted"


@dataclass(frozen=True, slots=True)
class JournalEntryReversed(LedgerEvent):
    """Outbox-событие при реверсировании записи в журнале."""

    event_type: ClassVar[str] = "ledger.journal_entry.reversed"
