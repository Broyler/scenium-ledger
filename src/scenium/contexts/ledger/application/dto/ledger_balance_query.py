# contexts/ledger/application/dto/ledger_balance_query.py


from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from scenium.contexts.ledger.application.errors import (
    LedgerBalanceQueryInvalidError,
    LedgerBalanceQueryTooBroadError,
)
from scenium.contexts.ledger.domain.primitives import LedgerOwnerRef
from scenium.contexts.ledger.domain.value_objects import (
    AccountOwnerType,
    LedgerAccountCode,
    LedgerAccountRef,
    LedgerDimensions,
)
from scenium.shared.domain.helpers import is_tz_aware
from scenium.shared.domain.value_objects import Currency


class LedgerBalanceGroupBy(Enum):
    """Перечисление возможных group-by свойств счета ledger."""

    ACCOUNT = "ACCOUNT"
    ACCOUNT_CODE = "ACCOUNT_CODE"
    OWNER = "OWNER"
    ORGANIZER = "ORGANIZER"
    EVENT = "EVENT"
    SESSION = "SESSION"
    ORDER = "ORDER"
    PAYMENT = "PAYMENT"
    REFUND = "REFUND"


@dataclass(frozen=True, slots=True)
class GetAccountBalanceQuery:
    """Запрос на получение баланса одного счета в ledger."""

    account_ref: LedgerAccountRef
    dimensions: LedgerDimensions = field(default_factory=LedgerDimensions)
    as_of: datetime | None = None


@dataclass(frozen=True, slots=True)
class LedgerBalanceQuery:
    """Список параметров фильтров для чтения балансов."""

    currency: Currency
    account_ref: LedgerAccountRef | None = None
    account_code: LedgerAccountCode | None = None
    owner_type: AccountOwnerType | None = None
    owner_ref: LedgerOwnerRef | None = None
    dimensions: LedgerDimensions = field(
        default_factory=LedgerDimensions,
    )
    group_by: tuple[LedgerBalanceGroupBy, ...] = ()
    as_of: datetime | None = None

    def _check_if_filter_possible(self) -> None:
        if self.owner_ref is not None:
            if self.owner_type != AccountOwnerType.ORGANIZER:
                raise LedgerBalanceQueryInvalidError

            if self.account_code is not None:
                if not LedgerAccountRef.requires_owner(self.account_code):
                    raise LedgerBalanceQueryInvalidError

                if AccountOwnerType.ORGANIZER not in (
                    LedgerAccountRef.allowed_owner_types(self.account_code)
                ):
                    raise LedgerBalanceQueryInvalidError

        if self.account_code and self.owner_type:
            allowed = LedgerAccountRef.allowed_owner_types(self.account_code)
            if self.owner_type not in allowed:
                raise LedgerBalanceQueryInvalidError

    def __post_init__(self) -> None:
        if self.account_ref and any(
            (self.account_code, self.owner_type, self.owner_ref),
        ):
            raise LedgerBalanceQueryInvalidError

        if self.account_ref and self.currency != self.account_ref.currency:
            raise LedgerBalanceQueryInvalidError

        if self.as_of is not None and not is_tz_aware(self.as_of):
            raise LedgerBalanceQueryInvalidError

        if len(set(self.group_by)) != len(self.group_by):
            raise LedgerBalanceQueryInvalidError

        self._check_if_filter_possible()

        if (
            not self.account_ref
            and not self.account_code
            and not self.owner_type
            and (self.dimensions == LedgerDimensions() and not self.group_by)
        ):
            raise LedgerBalanceQueryTooBroadError
