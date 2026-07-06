# contexts/ledger/domain/value_objects/account_owner_type.py

from enum import Enum


class AccountOwnerType(Enum):
    """Тип владельца счета."""

    PLATFORM = "PLATFORM"
    ORGANIZER = "ORGANIZER"
    PSP = "PSP"
    TAX_AUTHORITY = "TAX_AUTHORITY"
