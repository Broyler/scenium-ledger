# contexts/ledger/application/errors.py

from dataclasses import dataclass

from scenium.contexts.ledger.domain.primitives import (
    JournalEntryId,
    LedgerIdempotencyKey,
)
from scenium.contexts.ledger.domain.value_objects import LedgerAccountRef
from scenium.shared.application.errors import ApplicationError
from scenium.shared.domain.value_objects import Currency


@dataclass(frozen=True, slots=True)
class LedgerEntryIdempotencyConflictError(ApplicationError):
    """Ошибка, для одинакового ключа идемпотентности разные данные."""

    idempotency_key: LedgerIdempotencyKey


@dataclass(frozen=True, slots=True)
class LedgerEntryNotFoundError(ApplicationError):
    """Ошибка, запись в журнале не найдена."""

    entry_id: JournalEntryId


@dataclass(frozen=True, slots=True)
class LedgerUnsafeNegativeBalanceError(ApplicationError):
    """Ошибка, отрицательные балансы в счетах, где это небезопасно."""


@dataclass(frozen=True, slots=True)
class LedgerReverseEntryAlreadyExistsError(ApplicationError):
    """Ошибка, запись в журнале уже была сторнирована."""

    original_entry_id: JournalEntryId


@dataclass(frozen=True, slots=True)
class LedgerBalanceQueryInvalidError(ApplicationError):
    """Ошибка, запрос на получение баланса в ledger некорректный."""


@dataclass(frozen=True, slots=True)
class LedgerBalanceQueryTooBroadError(ApplicationError):
    """Ошибка, запрос на получение баланса слишком широкий."""


@dataclass(frozen=True, slots=True)
class LedgerPortReturnedMultipleBalancesError(ApplicationError):
    """Ошибка, порт чтения балансов вернул несколько строчек."""

    account_ref: LedgerAccountRef
    returned_count: int


@dataclass(frozen=True, slots=True)
class LedgerPortReturnedWrongDataError(ApplicationError):
    """Ошибка, порт чтения балансов вернул не запрошенные данные."""

    requested_currency: Currency
    got_currency: Currency
    requested_account_ref: LedgerAccountRef
    got_account_ref: LedgerAccountRef


class LedgerPersistenceConflictError(ApplicationError):
    """Ledger entry нарушает append-only uniqueness contract."""


class LedgerPersistenceCorruptedError(ApplicationError):
    """Persisted Ledger entry не проходит domain-валидацию."""
