# contexts/ledger/domain/entities/ledger_line.py

from dataclasses import dataclass

from scenium.contexts.ledger.domain.errors import (
    LedgerLineAccountCurrencyMismatchError,
    LedgerLineAmountNotPositiveError,
)
from scenium.contexts.ledger.domain.primitives import LedgerLineId
from scenium.contexts.ledger.domain.value_objects import (
    LedgerAccountRef,
    LedgerDimensions,
    LedgerDirection,
)
from scenium.shared.domain.value_objects import Money


@dataclass(frozen=True, slots=True)
class LedgerLine:
    """Стройка, единичная запись в ledger."""

    line_id: LedgerLineId
    account_ref: LedgerAccountRef
    direction: LedgerDirection
    amount: Money
    dimensions: LedgerDimensions
    memo: str | None

    def __post_init__(self) -> None:
        if self.amount.amount_minor <= 0:
            raise LedgerLineAmountNotPositiveError

        if self.amount.currency != self.account_ref.currency:
            raise LedgerLineAccountCurrencyMismatchError

        if isinstance(self.memo, str):
            memo_normalized = self.memo.strip()
            if not memo_normalized:
                object.__setattr__(self, "memo", None)
            else:
                object.__setattr__(self, "memo", memo_normalized)
