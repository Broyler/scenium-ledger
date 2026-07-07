# contexts/ledger/application/usecases/get_ledger_balances.py

from scenium.contexts.ledger.application.dto import (
    LedgerBalanceProjection,
    LedgerBalanceQuery,
)
from scenium.contexts.ledger.application.ports import (
    LedgerBalanceReadPort,
    LedgerUnitOfWork,
)


class GetLedgerBalancesUseCase:
    """Получение балансов ledger."""

    def __init__(
        self,
        uow: LedgerUnitOfWork,
        balance_port: LedgerBalanceReadPort,
    ) -> None:
        self._uow = uow
        self._balance_port = balance_port

    async def __call__(
        self,
        query: LedgerBalanceQuery,
    ) -> LedgerBalanceProjection:
        """Получает проекцию балансов ledger."""
        async with self._uow:
            return await self._balance_port.get_balances(query)
