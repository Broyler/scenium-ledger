# shared/application/ports/clock_protocol.py
from datetime import datetime
from typing import Protocol


class ClockProtocol(Protocol):
    """Протокол часов, должен реализовывать метод .now() -> datetime."""

    def now(self) -> datetime:
        """Метод должен возвращать текущее время согласно часам."""
        ...
