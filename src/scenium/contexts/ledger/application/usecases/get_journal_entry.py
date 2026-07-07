# contexts/ledger/application/usecases_get_journal_entry.py

from scenium.contexts.ledger.application.errors import LedgerEntryNotFoundError
from scenium.contexts.ledger.application.ports import LedgerUnitOfWork
from scenium.contexts.ledger.domain.dto import JournalEntryProjection
from scenium.contexts.ledger.domain.primitives import JournalEntryId


class GetJournalEntryUseCase:
    """Получает запись в журнале ledger по entry id."""

    def __init__(self, uow: LedgerUnitOfWork) -> None:
        self._uow = uow

    async def __call__(
        self,
        entry_id: JournalEntryId,
    ) -> JournalEntryProjection:
        """Находит запись в журнале."""
        async with self._uow:
            entry = await self._uow.entries.get(entry_id)
            if entry is None:
                raise LedgerEntryNotFoundError(entry_id)
            return entry.to_projection()
