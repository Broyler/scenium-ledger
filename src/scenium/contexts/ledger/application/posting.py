from datetime import datetime

from ulid import ULID

from scenium.contexts.ledger.application.dto import PostJournalEntryCommand
from scenium.contexts.ledger.application.dto.idempotency_fingerprint import (
    IdempotencyFingerprint,
    LineFingerprint,
)
from scenium.contexts.ledger.domain.dto import CreateJournalEntryData
from scenium.contexts.ledger.domain.entities import LedgerLine
from scenium.contexts.ledger.domain.primitives import (
    JournalEntryId,
    LedgerLineId,
)


def build_fingerprint_from_post_command(
    command: PostJournalEntryCommand,
) -> IdempotencyFingerprint:
    """Собирает отпечаток идемпотетности по команде создания записи."""
    return IdempotencyFingerprint(
        source_ref=command.source_ref,
        occurred_at=command.occurred_at,
        description=command.description,
        lines=tuple(
            LineFingerprint(
                memo=line.memo,
                amount_minor=line.amount.amount_minor,
                direction=line.direction,
                account_code=line.account_ref.account_code,
                owner_type=line.account_ref.owner_type,
                owner_ref=line.account_ref.owner_ref,
                currency=line.amount.currency,
                dimensions=line.dimensions,
            )
            for line in command.lines
        ),
    )


def build_create_entry_data(
    entry_id: JournalEntryId,
    command: PostJournalEntryCommand,
    now: datetime,
) -> CreateJournalEntryData:
    """Собирает данные новой JournalEntry без persistence и commit."""
    return CreateJournalEntryData(
        entry_id=entry_id,
        source_ref=command.source_ref,
        idempotency_key=command.idempotency_key,
        occurred_at=command.occurred_at,
        posted_at=now,
        description=command.description,
        lines=tuple(
            LedgerLine(
                line_id=LedgerLineId(ULID()),
                account_ref=line.account_ref,
                direction=line.direction,
                amount=line.amount,
                dimensions=line.dimensions,
                memo=line.memo,
            )
            for line in command.lines
        ),
    )
