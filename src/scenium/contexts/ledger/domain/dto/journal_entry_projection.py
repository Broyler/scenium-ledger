# contexts/ledger/domain/dto/journal_entry_projection.py

from dataclasses import dataclass
from datetime import datetime

from scenium.contexts.ledger.domain.entities import LedgerLine
from scenium.contexts.ledger.domain.primitives import (
    JournalEntryId,
    LedgerIdempotencyKey,
)
from scenium.contexts.ledger.domain.value_objects import (
    JournalEntryStatus,
    LedgerSourceRef,
)


@dataclass(frozen=True, slots=True)
class JournalEntryProjection:
    """Проекция данных записи журнала."""

    entry_id: JournalEntryId
    source_ref: LedgerSourceRef
    idempotency_key: LedgerIdempotencyKey
    occurred_at: datetime
    posted_at: datetime
    description: str | None
    lines: tuple[LedgerLine, ...]
    status: JournalEntryStatus
    reversal_of_entry_id: JournalEntryId | None
