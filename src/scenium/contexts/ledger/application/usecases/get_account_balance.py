# contexts/ledger/application/usecases/get_account_balance.py

from scenium.contexts.ledger.application.dto import (
    GetAccountBalanceQuery,
    LedgerAccountBalance,
    LedgerBalanceGroupBy,
    LedgerBalanceQuery,
)
from scenium.contexts.ledger.application.errors import (
    LedgerPortReturnedMultipleBalancesError,
    LedgerPortReturnedWrongDataError,
)
from scenium.contexts.ledger.application.ports import (
    LedgerBalanceReadPort,
    LedgerUnitOfWork,
)
from scenium.shared.domain.value_objects import Money


class GetAccountBalanceUseCase:
    """Получение баланса счета в ledger."""

    def __init__(
        self,
        uow: LedgerUnitOfWork,
        balance_port: LedgerBalanceReadPort,
    ) -> None:
        self._uow = uow
        self._balance_port = balance_port

    async def __call__(
        self,
        query: GetAccountBalanceQuery,
    ) -> LedgerAccountBalance:
        """Получает баланс счета в ledger."""
        async with self._uow:
            balances = await self._balance_port.get_balances(
                LedgerBalanceQuery(
                    currency=query.account_ref.currency,
                    account_ref=query.account_ref,
                    dimensions=query.dimensions,
                    group_by=(LedgerBalanceGroupBy.ACCOUNT,),
                    as_of=query.as_of,
                ),
            )
            if len(balances.balances) == 0:
                return LedgerAccountBalance(
                    account_ref=query.account_ref,
                    dimensions=query.dimensions,
                    balance=Money(
                        currency=query.account_ref.currency,
                        amount_minor=0,
                    ),
                )

            if len(balances.balances) == 1:
                balance = balances.balances[0]
                if (
                    balance.account_ref != query.account_ref
                    or balance.balance.currency != query.account_ref.currency
                ):
                    raise LedgerPortReturnedWrongDataError(
                        requested_currency=query.account_ref.currency,
                        got_currency=balance.balance.currency,
                        requested_account_ref=query.account_ref,
                        got_account_ref=balance.account_ref,
                    )
                return balances.balances[0]

            raise LedgerPortReturnedMultipleBalancesError(
                account_ref=query.account_ref,
                returned_count=len(balances.balances),
            )
