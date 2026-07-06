# contexts/ledger/domain/events.py


from scenium.shared.domain.events import DomainEvent


class LedgerEvent(DomainEvent):
    """Базовый объект событий в ledger-журнале."""

    aggregate_type = "ledger.journal_entry"


class JournalEntryPosted(LedgerEvent):
    """Outbox событие при новой записи в журнале."""

    event_type = "ledger.journal_entry.posted"


class JournalEntryReversed(LedgerEvent):
    """Outbox-событие при реверсировании записи в журнале."""

    event_type = "ledger.journal_entry.reversed"
