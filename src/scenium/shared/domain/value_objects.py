# shared/domain/value_objects.py
from dataclasses import dataclass

from scenium.shared.domain.constants import SHA_256_LEN
from scenium.shared.domain.errors import (
    InvalidCurrencyCodeFormatError,
    InvalidCurrencyMinorPlacesError,
    InvalidRevisionVersionError,
    InvalidSHA256FingerprintError,
    NegativeMoneyError,
)

ISO_4217_CHAR_COUNT = 3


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

    def __post_init__(self) -> None:
        if self.minor_places < 0:
            raise InvalidCurrencyMinorPlacesError

        code = self.code.strip()
        if (
            not code
            or not code.isupper()
            or not len(code) == ISO_4217_CHAR_COUNT
        ):
            raise InvalidCurrencyCodeFormatError


@dataclass(frozen=True, slots=True)
class Money:
    """Дата-класс для денежной суммы."""

    currency: Currency
    amount_minor: int

    def __post_init__(self) -> None:
        if self.amount_minor < 0:
            raise NegativeMoneyError


@dataclass(frozen=True, slots=True)
class SHA256Fingerprint:
    """Отпечаток хэша SHA-256."""

    value: str

    def __post_init__(self) -> None:
        if len(self.value) != SHA_256_LEN or not all(
            char in "0123456789abcdef" for char in self.value
        ):
            raise InvalidSHA256FingerprintError
