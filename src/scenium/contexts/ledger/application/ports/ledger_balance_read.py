# contexts/ledger/application/ledger_balance_read.py

from typing import Protocol

from scenium.contexts.ledger.application.dto import (
    LedgerBalanceProjection,
    LedgerBalanceQuery,
)


class LedgerBalanceReadPort(Protocol):
    """Порт для чтения баланса счета ledger."""

    async def get_balances(
        self,
        query: LedgerBalanceQuery,
    ) -> LedgerBalanceProjection:
        """Считает и возвращает балансы счетов в ledger."""
        ...
