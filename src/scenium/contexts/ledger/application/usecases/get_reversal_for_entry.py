# contexts/ledger/application/usecases/get_reversal_for_entry.py

from scenium.contexts.ledger.application.ports import LedgerUnitOfWork
from scenium.contexts.ledger.domain.dto import JournalEntryProjection
from scenium.contexts.ledger.domain.primitives import JournalEntryId


class GetReversalForEntryUseCase:
    """Получение сторнированной записи по id оригинальной."""

    def __init__(self, uow: LedgerUnitOfWork) -> None:
        self._uow = uow

    async def __call__(
        self,
        original_entry_id: JournalEntryId,
    ) -> JournalEntryProjection | None:
        """Ищет сторнированную запись по id оригинала."""
        async with self._uow:
            reversal_id = await self._uow.entries.get_reversal_entry_id(
                original_entry_id,
            )
            if reversal_id is None:
                return None

            reversal_entry = await self._uow.entries.get_required(reversal_id)
            return reversal_entry.to_projection()
