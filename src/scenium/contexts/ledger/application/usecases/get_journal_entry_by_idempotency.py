# contexts/ledger/application/usecases/get_journal_entry_by_idempotency.py

from scenium.contexts.ledger.application.ports import LedgerUnitOfWork
from scenium.contexts.ledger.domain.dto import JournalEntryProjection
from scenium.contexts.ledger.domain.primitives import LedgerIdempotencyKey


class GetJournalEntryByIdempotencyKeyUseCase:
    """Получение записи ledger-журнала по ключу идемпотентности."""

    def __init__(self, uow: LedgerUnitOfWork) -> None:
        self._uow = uow

    async def __call__(
        self,
        key: LedgerIdempotencyKey,
    ) -> JournalEntryProjection | None:
        """Получает запись в журнале по ключу идемпотентности."""
        async with self._uow:
            entry = await self._uow.entries.get_by_idempotency_key(key)
            return None if entry is None else entry.entry.to_projection()
