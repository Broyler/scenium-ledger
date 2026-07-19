# shared/domain/events.py

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import ClassVar

from ulid import ULID


class OutboxStatus(Enum):
    """Объект типов статуса outbox события."""

    PENDING = "PENDING"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


@dataclass(frozen=True, slots=True)
class DomainEvent:
    """Объект outbox события доменного уровня."""

    aggregate_id: ULID
    payload: Mapping[str, object] = field(default_factory=dict)

    event_type: ClassVar[str]
    aggregate_type: ClassVar[str]
    schema_version: ClassVar[int] = 1
