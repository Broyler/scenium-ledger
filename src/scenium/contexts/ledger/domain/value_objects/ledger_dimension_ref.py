# contexts/ledger/domain/value_objects/ledger_dimension_ref.py


from dataclasses import dataclass

from scenium.contexts.ledger.domain.errors import LedgerRefEmptyError


@dataclass(frozen=True, slots=True)
class LedgerDimensionRef:
    """Объект данных измерений журнала учета (ledger)."""

    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip()
        if not normalized:
            raise LedgerRefEmptyError
        object.__setattr__(self, "value", normalized)
