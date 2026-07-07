# contexts/ledger/application/dto/post_ledger_line.py

from dataclasses import dataclass

from scenium.contexts.ledger.domain.value_objects import (
    LedgerAccountRef,
    LedgerDimensions,
    LedgerDirection,
)
from scenium.shared.domain.value_objects import Money


@dataclass(frozen=True, slots=True)
class PostLedgerLineCommand:
    """Данные для команды создания проводки в ledger."""

    account_ref: LedgerAccountRef
    direction: LedgerDirection
    amount: Money
    dimensions: LedgerDimensions
    memo: str | None
