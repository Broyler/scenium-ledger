# shared/domain/events.py

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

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
    payload: dict[str, Any] = field(default_factory=dict)
    status: EventStatus = EventStatus.PENDING
    # created_at - infra/app?
