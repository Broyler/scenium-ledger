# shared/domain/errors.py


class DomainError(Exception):
    """Базовый класс ошибки доменного уровня."""


class InvalidRevisionVersionError(DomainError):
    """Ошибка, неверная версия ревизии объекта."""


class NegativeMoneyError(DomainError):
    """Ошибка, отрицательная сумма денег."""
