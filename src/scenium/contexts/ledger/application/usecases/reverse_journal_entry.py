# contexts/ledger/application/usecases/reverse_journal_entry.py


from ulid import ULID

from scenium.contexts.ledger.application.dto import (
    ReverseIdempotencyFingerprint,
    ReverseJournalEntryCommand,
)
from scenium.contexts.ledger.application.errors import (
    LedgerEntryIdempotencyConflictError,
    LedgerReverseEntryAlreadyExistsError,
)
from scenium.contexts.ledger.application.ports import LedgerUnitOfWork
from scenium.contexts.ledger.domain.aggregates import JournalEntry
from scenium.contexts.ledger.domain.dto import JournalEntryProjection
from scenium.contexts.ledger.domain.primitives import (
    JournalEntryId,
    LedgerLineId,
)
from scenium.shared.application.ports import ClockProtocol


class ReverseJournalEntryUseCase:
    """Сторнирование журнальной записи ledger."""

    def __init__(self, uow: LedgerUnitOfWork, clock: ClockProtocol) -> None:
        self._uow = uow
        self._clock = clock

    async def __call__(
        self,
        command: ReverseJournalEntryCommand,
    ) -> JournalEntryProjection:
        """Сторнирует запись в ledger."""
        now = self._clock.now()
        fingerprint = ReverseIdempotencyFingerprint(
            source_ref=command.source_ref,
            original_entry_id=command.original_entry_id,
            occurred_at=command.occurred_at,
            description=command.description,
        ).hash()

        async with self._uow:
            existing = await self._uow.entries.get_by_idempotency_key(
                command.idempotency_key,
            )
            if existing:
                if existing.fingerprint == fingerprint:
                    return existing.entry.to_projection()
                raise LedgerEntryIdempotencyConflictError(
                    idempotency_key=command.idempotency_key,
                )

            original = await self._uow.entries.get_required(
                command.original_entry_id,
            )
            if await self._uow.entries.exists_reversal_for(
                command.original_entry_id,
            ):
                raise LedgerReverseEntryAlreadyExistsError(
                    command.original_entry_id,
                )

            new_line_ids = tuple(
                LedgerLineId(ULID()) for _ in range(len(original.lines))
            )
            entry = JournalEntry.create_reversal(
                original=original.to_projection(),
                reversal_entry_id=JournalEntryId(ULID()),
                idempotency_key=command.idempotency_key,
                occurred_at=command.occurred_at,
                posted_at=now,
                source_ref=command.source_ref,
                description=command.description,
                line_ids=new_line_ids,
            )

            await self._uow.entries.add(entry, fingerprint)
            await self._uow.collect_events(entry.pull_events())
            await self._uow.commit()

        return entry.to_projection()
