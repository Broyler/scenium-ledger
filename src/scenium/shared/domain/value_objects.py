# shared/domain/value_objects.py
from dataclasses import dataclass

from scenium.shared.domain.errors import (
    InvalidRevisionVersionError,
    NegativeMoneyError,
)


@dataclass(frozen=True, slots=True)
class Revision:
    """Дата-класс описания версии ревизии карты зала."""

    version: int

    def __post_init__(self) -> None:
        if self.version < 1:
            raise InvalidRevisionVersionError

    def next(self) -> "Revision":
        """Метод возвращает следующую ревизию карты."""
        return Revision(version=self.version + 1)


@dataclass(frozen=True, slots=True)
class Currency:
    """Дата-класс для валюты."""

    code: str
    minor_places: int


@dataclass(frozen=True, slots=True)
class Money:
    """Дата-класс для денежной суммы."""

    currency: Currency
    amount_minor: int

    def __post_init__(self) -> None:
        if self.amount_minor < 0:
            raise NegativeMoneyError
