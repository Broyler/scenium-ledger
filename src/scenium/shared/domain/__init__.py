# shared/domain/__init__.py
from .errors import DomainError
from .seat_fingerprint_contract import SeatFingerprintContract

__all__ = ["DomainError", "SeatFingerprintContract"]
