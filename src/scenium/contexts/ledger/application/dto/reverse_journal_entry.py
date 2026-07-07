# contexts/ledger/application/dto/reverse_journal_entry.py

from dataclasses import dataclass
from datetime import datetime

from scenium.contexts.ledger.domain.primitives import (
    JournalEntryId,
    LedgerIdempotencyKey,
)
from scenium.contexts.ledger.domain.value_objects import LedgerSourceRef


@dataclass(frozen=True, slots=True)
class ReverseJournalEntryCommand:
    """Данные для команды сторнирования записи."""

    original_entry_id: JournalEntryId
    source_ref: LedgerSourceRef
    idempotency_key: LedgerIdempotencyKey
    occurred_at: datetime
    description: str | None
