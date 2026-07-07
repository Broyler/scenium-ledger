# contexts/ledger/application/errors.py

from dataclasses import dataclass

from scenium.contexts.ledger.domain.primitives import (
    JournalEntryId,
    LedgerIdempotencyKey,
)
from scenium.shared.application.errors import ApplicationError


@dataclass(frozen=True, slots=True)
class LedgerEntryIdempotencyConflictError(ApplicationError):
    """Ошибка, для одинакового ключа идемпотентности разные данные."""

    idempotency_key: LedgerIdempotencyKey


@dataclass(frozen=True, slots=True)
class LedgerEntryNotFoundError(ApplicationError):
    """Ошибка, запись в журнале не найдена."""

    entry_id: JournalEntryId


@dataclass(frozen=True, slots=True)
class LedgerEntryAlreadyReversedError(ApplicationError):
    """Ошибка, запись уже была сторнирована ранее."""

    entry_id: JournalEntryId
    reversed_entry_id: JournalEntryId


@dataclass(frozen=True, slots=True)
class LedgerUnsafeNegativeBalanceError(ApplicationError):
    """Ошибка, отрицательные балансы в счетах, где это небезопасно."""
