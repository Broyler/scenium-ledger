# shared/domain/seat_fingerprint_contract.py
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SeatFingerprintContract:
    """Контракт отпечатка места.

    Клиент мероприятия, которое может изменять цену и другие существенные
    параметры на места, во время их продажи, должны передавать к каждому месту
    информацию о нём, например, цену.

    Attributes:
        version (int): Номер версии контракта отпечатка
        allow_empty (bool): Разрешены ли пустые снимки
        pass_fields (tuple[str, ...]): Список необходимых полей данных

    """

    version: int
    allow_empty: bool
    pass_fields: tuple[str, ...]
