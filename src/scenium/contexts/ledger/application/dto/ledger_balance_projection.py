# contexts/ledger/application/dto/ledger_balance_projection.py

from dataclasses import dataclass
from datetime import datetime

from scenium.contexts.ledger.application.dto import LedgerAccountBalance
from scenium.shared.domain.value_objects import Currency


@dataclass(frozen=True, slots=True)
class LedgerBalanceProjection:
    """Проекция баланса в ledger, результат запроса чтения."""

    balances: tuple[LedgerAccountBalance, ...]
    currency: Currency
    as_of: datetime | None
