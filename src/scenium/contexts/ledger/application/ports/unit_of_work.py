# contexts/ledger/application/ports/unit_of_work.py

from collections.abc import Iterable
from types import TracebackType
from typing import Protocol, Self

from scenium.contexts.ledger.application.ports import JournalEntryRepository
from scenium.shared.application.ports import EventOutbox
from scenium.shared.domain.events import DomainEvent


class LedgerUnitOfWork(Protocol):
    """Unit of work для ledger."""

    @property
    def entries(self) -> JournalEntryRepository:
        """Возвращает repository записей текущего scope."""
        ...

    @property
    def outbox(self) -> EventOutbox:
        """Возвращает transactional outbox текущего scope."""
        ...

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Если выход без commit, реализация обязана .rollback()."""
        ...

    async def commit(self) -> None:
        """Метод для сохранения изменений."""
        ...

    async def rollback(self) -> None:
        """Метод для отката изменений."""
        ...

    async def collect_events(self, events: Iterable[DomainEvent]) -> None:
        """Метод должен собирать (добавлять) события в oubox."""
        ...
