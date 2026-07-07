# contexts/ledger/application/ports/journal_entry_repo.py

from dataclasses import dataclass
from typing import Protocol

from scenium.contexts.ledger.domain.aggregates.journal_entry import (
    JournalEntry,
)
from scenium.contexts.ledger.domain.primitives import (
    JournalEntryId,
    LedgerIdempotencyKey,
)
from scenium.shared.domain.value_objects import SHA256Fingerprint


@dataclass(frozen=True, slots=True)
class IdempotentJournalEntry:
    """Идемпотентная запись в журнале.

    Имеет приложенный отпечаток идемпотентности.
    """

    entry: JournalEntry
    fingerprint: SHA256Fingerprint


class JournalEntryRepository(Protocol):
    """Протокол записей в журнал ledger.

    Ключ идемпотентности строго уникален.
    Повторная попытка добавления с одинаковым ключем проверяется
    по снимку отпечатка.
    reversal_of_entry_id должен быть уникальным (или None).
    entry_id должен быть уникальным.
    id проводок должны быть уникальные.
    созданные записи НЕ должны быть изменяемы.
    """

    async def add(
        self,
        entry: JournalEntry,
        fingerprint: SHA256Fingerprint,
    ) -> None:
        """Метод должен добавлять в репозиторий запись."""
        ...

    async def get(self, entry_id: JournalEntryId) -> JournalEntry | None:
        """Метод должен находить запись по id; None если нет."""

    async def get_required(self, entry_id: JournalEntryId) -> JournalEntry:
        """Метод должен возвращать запись по id.

        Если записи нет, должна быть ошибка.
        """
        ...

    async def get_by_idempotency_key(
        self,
        idempotency_key: LedgerIdempotencyKey,
    ) -> IdempotentJournalEntry | None:
        """Метод должен находить запись по ключу идемпотентности.

        Возвращает None если такого платежа нет.
        Ключ идемпотентности строго уникален.
        Возвращает идемпотентную запись с отпечатком.
        """
        ...

    async def exists_reversal_for(self, entry_id: JournalEntryId) -> bool:
        """Возвращает True, если есть сторнированная запись для entry_id."""
        ...

    async def get_reversal_entry_id(
        self,
        original_entry_id: JournalEntryId,
    ) -> JournalEntryId | None:
        """Возвращает id сторнированной записи по оригиналу, или None."""
