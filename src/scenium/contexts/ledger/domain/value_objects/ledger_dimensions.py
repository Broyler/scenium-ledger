# contexts/ledger/domain/value_objects/ledger_dimensions.py

from dataclasses import dataclass

from scenium.contexts.ledger.domain.value_objects import LedgerDimensionRef


@dataclass(frozen=True, slots=True)
class LedgerDimensions:
    """Объект данных измерения журнала учета (ledger)."""

    organizer_ref: LedgerDimensionRef | None = None
    event_ref: LedgerDimensionRef | None = None
    session_ref: LedgerDimensionRef | None = None
    order_ref: LedgerDimensionRef | None = None
    payment_ref: LedgerDimensionRef | None = None
    refund_ref: LedgerDimensionRef | None = None
    payout_ref: LedgerDimensionRef | None = None
