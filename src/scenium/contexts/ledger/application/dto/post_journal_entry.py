# contexts/ledger/application/dto/post_journal_entry.py

from dataclasses import dataclass
from datetime import datetime

from scenium.contexts.ledger.domain.primitives import LedgerIdempotencyKey
from scenium.contexts.ledger.domain.value_objects import LedgerSourceRef

from .post_ledger_line import PostLedgerLineCommand


@dataclass(frozen=True, slots=True)
class PostJournalEntryCommand:
    """Данные для команды создания записи в ledger."""

    source_ref: LedgerSourceRef
    idempotency_key: LedgerIdempotencyKey
    occurred_at: datetime
    description: str | None
    lines: tuple[PostLedgerLineCommand, ...]
