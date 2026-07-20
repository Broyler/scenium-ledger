# contexts/ledger/application/usecases/post_journal_entry.py


from ulid import ULID

from scenium.contexts.ledger.application.dto import PostJournalEntryCommand
from scenium.contexts.ledger.application.errors import (
    LedgerEntryIdempotencyConflictError,
)
from scenium.contexts.ledger.application.ports import LedgerUnitOfWork
from scenium.contexts.ledger.application.posting import (
    build_create_entry_data,
    build_fingerprint_from_post_command,
)
from scenium.contexts.ledger.domain.aggregates import JournalEntry
from scenium.contexts.ledger.domain.dto import JournalEntryProjection
from scenium.contexts.ledger.domain.primitives import JournalEntryId
from scenium.shared.application.ports import ClockProtocol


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
            fingerprint = build_fingerprint_from_post_command(command)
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
                build_create_entry_data(entry_id, command, now),
            )
            await self._uow.entries.add(entry, fingerprint.hash())
            await self._uow.collect_events(entry.pull_events())
            await self._uow.commit()
        return entry.to_projection()
