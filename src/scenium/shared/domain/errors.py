# shared/domain/errors.py


class DomainError(Exception):
    """Базовый класс ошибки доменного уровня."""


class InvalidRevisionVersionError(DomainError):
    """Ошибка, неверная версия ревизии объекта."""


class NegativeMoneyError(DomainError):
    """Ошибка, отрицательная сумма денег."""


class InvalidCurrencyMinorPlacesError(DomainError):
    """Ошибка, число минорных знаков валюты должно быть >= 0."""


class InvalidCurrencyCodeFormatError(DomainError):
    """Ошибка, неверный формат кода денежной валюты.

    Должно быть в формате ISO-4217, три заглавные символа.
    """


class InvalidSHA256FingerprintError(DomainError):
    """Ошибка, неверный формат SHA256 хеша в отпечатке платежа."""


class MoneyCurrencyMismatchError(DomainError):
    """Ошибка, нельзя сложить деньги с разными валютами."""
