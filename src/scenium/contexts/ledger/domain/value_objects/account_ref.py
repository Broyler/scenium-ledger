# contexts/ledger/domain/value_objects/account_ref.py


from dataclasses import dataclass

from scenium.contexts.ledger.domain.errors import (
    LedgerAccountOwnerNotAllowedError,
    LedgerAccountOwnerRequiredError,
)
from scenium.contexts.ledger.domain.primitives import LedgerOwnerRef
from scenium.contexts.ledger.domain.value_objects import (
    AccountOwnerType,
    LedgerAccountCode,
)
from scenium.shared.domain.value_objects import Currency


@dataclass(frozen=True, slots=True)
class LedgerAccountRef:
    """Ссылка на счет в ledger учете."""

    account_code: LedgerAccountCode
    owner_type: AccountOwnerType
    owner_ref: LedgerOwnerRef | None
    currency: Currency

    def __post_init__(self) -> None:
        if self.requires_owner(self.account_code) and self.owner_ref is None:
            raise LedgerAccountOwnerRequiredError

        if (
            not self.requires_owner(self.account_code)
            and self.owner_ref is not None
        ):
            raise LedgerAccountOwnerNotAllowedError

        if self.owner_type not in self.allowed_owner_types(self.account_code):
            raise LedgerAccountOwnerNotAllowedError

    @staticmethod
    def requires_owner(account_code: LedgerAccountCode) -> bool:
        """Возвращает True, если код владельца счета требует владельца."""
        return account_code in (
            LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
            LedgerAccountCode.ORGANIZER_PRINCIPAL_ADVANCE_RECEIVABLE,
            LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
            LedgerAccountCode.ORGANIZER_PLATFORM_FUNDED_SALE_PAYABLE,
            LedgerAccountCode.ORGANIZER_PAYOUT_PENDING_PAYABLE,
        )

    @staticmethod
    def allowed_owner_types(
        account_code: LedgerAccountCode,
    ) -> frozenset[AccountOwnerType]:
        """Возвращает frozenset список разрешенных типов владельцев счета."""
        if account_code in (
            LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
            LedgerAccountCode.ORGANIZER_PRINCIPAL_ADVANCE_RECEIVABLE,
            LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
            LedgerAccountCode.ORGANIZER_PLATFORM_FUNDED_SALE_PAYABLE,
            LedgerAccountCode.ORGANIZER_PAYOUT_PENDING_PAYABLE,
        ):
            return frozenset((AccountOwnerType.ORGANIZER,))

        if account_code in (
            LedgerAccountCode.TAX_PAYABLE_B2C,
            LedgerAccountCode.TAX_PAYABLE_B2B,
            LedgerAccountCode.TAX_ROUNDING_PAYABLE,
        ):
            return frozenset((AccountOwnerType.TAX_AUTHORITY,))

        return frozenset((AccountOwnerType.PLATFORM,))
