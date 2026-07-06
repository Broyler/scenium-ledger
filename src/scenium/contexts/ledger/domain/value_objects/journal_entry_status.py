# contexts/ledger/domain/value_objects/journal_entry_status.py

from enum import Enum


class JournalEntryStatus(Enum):
    """Статус записи в ledger-журнале."""

    POSTED = "POSTED"
    REVERSED = "REVERSED"
