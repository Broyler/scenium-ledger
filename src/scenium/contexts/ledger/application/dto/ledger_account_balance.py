# contexts/ledger/application/dto/ledger_account_balance.py


from dataclasses import dataclass

from scenium.contexts.ledger.domain.value_objects import (
    LedgerAccountRef,
    LedgerDimensions,
)
from scenium.shared.domain.value_objects import Money


@dataclass(frozen=True, slots=True)
class LedgerAccountBalance:
    """Строка баланса в ledger."""

    account_ref: LedgerAccountRef
    dimensions: LedgerDimensions
    balance: Money
