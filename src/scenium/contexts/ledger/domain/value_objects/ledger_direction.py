# contexts/ledger/domain/value_objects/ledger_direction.py

from enum import Enum


class LedgerDirection(Enum):
    """Направление записи в журнале. Дебит/кредит."""

    DEBIT = "DEBIT"
    CREDIT = "CREDIT"

    @staticmethod
    def switch(direction: "LedgerDirection") -> "LedgerDirection":
        """Меняет направление, реверсирует."""
        if direction == LedgerDirection.DEBIT:
            return LedgerDirection.CREDIT
        return LedgerDirection.DEBIT
