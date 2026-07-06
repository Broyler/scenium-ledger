# contexts/ledger/domain/errors.py


from scenium.shared.domain import DomainError


class JournalEntryLinesTooFewError(DomainError):
    """Ошибка, не хватает строчек в записи журнала - минимум 2."""


class JournalEntryMissingDebitError(DomainError):
    """Ошибка, в записи журнала нет строчки дебита."""


class JournalEntryMissingCreditError(DomainError):
    """Ошибка, в записи журнала нет строчки кредита."""


class JournalEntryUnbalancedError(DomainError):
    """Ошибка, запись журнала несбалансирована (дебит != кредит)."""


class JournalEntryCurrencyMismatchError(DomainError):
    """Ошибка, валюты в записи журнала несовпадают."""


class JournalEntryDatetimeNotTzAwareError(DomainError):
    """Ошибка, дата и время в записи журнала не tz-aware."""


class LedgerLineAmountNotPositiveError(DomainError):
    """Ошибка, строчка в записи журнала не положительная.

    Нельзя использовать signed amount.
    """


class JournalEntryReversalOfReversalError(DomainError):
    """Ошибка, нельзя сторнировать уже сторнированную проводку."""


class LedgerLineAccountCurrencyMismatchError(DomainError):
    """Ошибка, валюта строчки записи и счета не совпадают."""


class LedgerReversalLineIdsCountMismatchError(DomainError):
    """Ошибка, количество id строчек сторнируемой проводки не совпадает."""


class LedgerAccountOwnerRequiredError(DomainError):
    """Ошибка, у счета должен быть владелец."""


class LedgerAccountOwnerNotAllowedError(DomainError):
    """Ошибка, владелец счета не разрешен."""


class LedgerAccountCodeInvalidForOwnerError(DomainError):
    """Ошибка, код счета неверный для такого владельца."""


class LedgerSourceRefInvalidError(DomainError):
    """Ошибка, ссылка на источник записи неверная."""


class JournalEntryReversalTargetRequiredError(DomainError):
    """Ошибка, для обратной записи журнала требуется цель."""


class JournalEntryReversalSelfReferenceError(DomainError):
    """Ошибка, сама запись не может быть целью реверса в журнале."""


class LedgerRefEmptyError(DomainError):
    """Ошибка, строка с ссылкой в ledger пуста."""


class LedgerEntryLineIdsNotUniqueError(DomainError):
    """Ошибка, id строчек в записи журнала не уникальны."""


class JournalEntryPostedBeforeOccurredError(DomainError):
    """Ошибка, строчка проводки не может быть создана раньше проведения."""
