# shared/domain/events.py

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum

from ulid import ULID


class EventStatus(Enum):
    """Объект типов статуса outbox события."""

    PENDING = "PENDING"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


@dataclass(frozen=True, slots=True)
class DomainEvent:
    """Объект outbox события доменного уровня."""

    aggregate_type: str
    aggregate_id: ULID
    event_type: str
    payload: Mapping[str, object] = field(default_factory=dict)
