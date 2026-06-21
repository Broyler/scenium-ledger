# shared/application/ports/event_outbox.py
from collections.abc import Iterable
from typing import Protocol

from scenium.shared.domain.events import DomainEvent


class EventOutbox(Protocol):
    """Порт outbox для событий."""

    def add(self, event: DomainEvent) -> None:
        """Добавляет событие в outbox."""

    def add_many(self, events: Iterable[DomainEvent]) -> None:
        """Добавляет несколько событий в outbox."""
