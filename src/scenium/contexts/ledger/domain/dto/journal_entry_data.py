# contexts/ledger/domain/dto/journal_entry_data.py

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
class CreateJournalEntryData:
    """Данные, необходимые для создания записи в журнал."""

    entry_id: JournalEntryId
    source_ref: LedgerSourceRef
    idempotency_key: LedgerIdempotencyKey
    occurred_at: datetime
    posted_at: datetime
    description: str | None
    lines: tuple[LedgerLine, ...]

    def to_rehydrate_data(self) -> "RehydrateJournalEntryData":
        """Преобразует объект данных для создания в полный набор данных."""
        return RehydrateJournalEntryData(
            entry_id=self.entry_id,
            source_ref=self.source_ref,
            idempotency_key=self.idempotency_key,
            occurred_at=self.occurred_at,
            posted_at=self.posted_at,
            description=self.description,
            lines=self.lines,
            status=JournalEntryStatus.POSTED,
            reversal_of_entry_id=None,
        )


@dataclass(frozen=True, slots=True)
class RehydrateJournalEntryData:
    """Данные, необходимые для регидрации записи журнала."""

    entry_id: JournalEntryId
    source_ref: LedgerSourceRef
    idempotency_key: LedgerIdempotencyKey
    occurred_at: datetime
    posted_at: datetime
    description: str | None
    lines: tuple[LedgerLine, ...]
    status: JournalEntryStatus
    reversal_of_entry_id: JournalEntryId | None
