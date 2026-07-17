# contexts/ledger/application/dto/idempotency_fingerprint.py

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from json import dumps

from scenium.contexts.ledger.domain.primitives import LedgerOwnerRef
from scenium.contexts.ledger.domain.value_objects import (
    AccountOwnerType,
    LedgerAccountCode,
    LedgerDimensionRef,
    LedgerDimensions,
    LedgerDirection,
    LedgerSourceRef,
)
from scenium.shared.domain.value_objects import Currency, SHA256Fingerprint


def dimension_value(ref: LedgerDimensionRef | None) -> str | None:
    """Представляет строковое значение измерения ledger."""
    return ref.value if ref else None


@dataclass(frozen=True, slots=True)
class LineFingerprint:
    """Отпечаток данных проводки в записи."""

    account_code: LedgerAccountCode
    owner_type: AccountOwnerType
    owner_ref: LedgerOwnerRef | None
    currency: Currency
    direction: LedgerDirection
    amount_minor: int
    dimensions: LedgerDimensions
    memo: str | None

    def __post_init__(self) -> None:
        if self.memo is not None:
            memo_normalized = self.memo.strip()
            if memo_normalized:
                object.__setattr__(self, "memo", memo_normalized)
            else:
                object.__setattr__(self, "memo", None)

    def hash(self) -> SHA256Fingerprint:
        """Метод хеширует каноничное представление проводки."""
        payload = {
            "account_code": str(self.account_code.value),
            "owner_type": str(self.owner_type.value),
            "owner_ref": self.owner_ref
            if self.owner_ref is not None
            else None,
            "currency_code": str(self.currency.code),
            "currency_minor_places": self.currency.minor_places,
            "direction": str(self.direction.value),
            "amount_minor": self.amount_minor,
            "dimensions": {
                "event_ref": dimension_value(self.dimensions.event_ref),
                "order_ref": dimension_value(self.dimensions.order_ref),
                "organizer_ref": dimension_value(
                    self.dimensions.organizer_ref,
                ),
                "payment_ref": dimension_value(self.dimensions.payment_ref),
                "payout_ref": dimension_value(self.dimensions.payout_ref),
                "refund_ref": dimension_value(self.dimensions.refund_ref),
                "session_ref": dimension_value(self.dimensions.session_ref),
            },
            "memo": self.memo,
        }
        return SHA256Fingerprint(
            sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest(),
        )


@dataclass(frozen=True, slots=True)
class IdempotencyFingerprint:
    """Отпечаток идемпотетности записи в ledger.

    Порядок проводок не имеет бизнес-смысла.
    """

    source_ref: LedgerSourceRef
    occurred_at: datetime
    description: str | None
    lines: tuple[LineFingerprint, ...]

    def __post_init__(self) -> None:
        if self.description is not None:
            description_normalized = self.description.strip()
            if description_normalized:
                object.__setattr__(self, "description", description_normalized)
            else:
                object.__setattr__(self, "description", None)

        lines_sorted = sorted(self.lines, key=lambda line: line.hash().value)
        object.__setattr__(self, "lines", tuple(lines_sorted))

    def hash(self) -> SHA256Fingerprint:
        """Хеширует каноничное представление снимка идемпотентности."""
        payload = {
            "source_ref": {
                "source_id": self.source_ref.source_id,
                "source_type": self.source_ref.source_type,
                "source_version": self.source_ref.source_version,
            },
            "occurred_at": self.occurred_at.isoformat(),
            "description": self.description,
            "lines": tuple(line.hash().value for line in self.lines),
        }
        return SHA256Fingerprint(
            sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest(),
        )
