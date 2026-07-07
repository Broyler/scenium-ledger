from __future__ import annotations

from typing import TYPE_CHECKING

from scenium.shared.application.ports import EventOutbox

if TYPE_CHECKING:
    from collections.abc import Iterable

    from scenium.shared.domain.events import DomainEvent


class FakeEventOutbox(EventOutbox):
    """In-memory outbox for ledger application tests."""

    def __init__(self) -> None:
        self.events: list[DomainEvent] = []
        self.add_count = 0
        self.add_many_count = 0

    def add(self, event: DomainEvent) -> None:
        self.events.append(event)
        self.add_count += 1

    def add_many(self, events: Iterable[DomainEvent]) -> None:
        self.add_many_count += 1
        for event in events:
            self.add(event)
