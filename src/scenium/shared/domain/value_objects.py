# shared/domain/value_objects.py
from dataclasses import dataclass

from scenium.shared.domain.errors import InvalidRevisionVersionError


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
