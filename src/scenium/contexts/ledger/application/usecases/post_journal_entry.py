# contexts/ledger/application/usecases/post_journal_entry.py


from datetime import datetime

from ulid import ULID

from scenium.contexts.ledger.application.dto import PostJournalEntryCommand
from scenium.contexts.ledger.application.dto.idempotency_fingerprint import (
    IdempotencyFingerprint,
    LineFingerprint,
)
from scenium.contexts.ledger.application.errors import (
    LedgerEntryIdempotencyConflictError,
)
from scenium.contexts.ledger.application.ports import LedgerUnitOfWork
from scenium.contexts.ledger.domain.aggregates import JournalEntry
from scenium.contexts.ledger.domain.dto import (
    CreateJournalEntryData,
    JournalEntryProjection,
)
from scenium.contexts.ledger.domain.entities import LedgerLine
from scenium.contexts.ledger.domain.primitives import (
    JournalEntryId,
    LedgerLineId,
)
from scenium.shared.application.ports import ClockProtocol


def _build_fingerprint_from_post_command(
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


def _build_create_entry_data(
    entry_id: JournalEntryId,
    command: PostJournalEntryCommand,
    now: datetime,
) -> CreateJournalEntryData:
    """Собирает объект данных для создания записи по команде, id и времени."""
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


class PostJournalEntryUseCase:
    """Создание новой записи в журнале."""

    def __init__(self, uow: LedgerUnitOfWork, clock: ClockProtocol) -> None:
        self._uow = uow
        self._clock = clock

    async def __call__(
        self,
        command: PostJournalEntryCommand,
    ) -> JournalEntryProjection:
        """Создает новую запись в журнале."""
        now = self._clock.now()
        async with self._uow:
            fingerprint = _build_fingerprint_from_post_command(command)
            existing = await self._uow.entries.get_by_idempotency_key(
                command.idempotency_key,
            )
            if existing:
                if fingerprint.hash() == existing.fingerprint:
                    # UoW реализация обязана rollback on no-commit
                    return existing.entry.to_projection()
                raise LedgerEntryIdempotencyConflictError(
                    idempotency_key=command.idempotency_key,
                )

            entry_id = JournalEntryId(ULID())
            entry = JournalEntry.create(
                _build_create_entry_data(entry_id, command, now),
            )
            await self._uow.entries.add(entry, fingerprint.hash())
            await self._uow.collect_events(entry.pull_events())
            await self._uow.commit()
        return entry.to_projection()
