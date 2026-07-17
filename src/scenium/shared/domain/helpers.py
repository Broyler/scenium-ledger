# shared/domain/helpers.py

from datetime import datetime

MAX_BPS_RATE = 10_000


def is_tz_aware(dt: datetime) -> bool:
    """Проверяет, согласован ли с часовым поясом datetime. True если да."""
    return dt.tzinfo is not None and dt.tzinfo.utcoffset(dt) is not None


def prorate_minor_units(amount_minor: int, rate_bps: int) -> int:
    """Распределяет minor units по bps с ROUND_HALF_UP."""
    if amount_minor < 0:
        raise ValueError("amount_minor cannot be negative")
    if not 0 <= rate_bps <= MAX_BPS_RATE:
        raise ValueError("rate_bps must be in range 0..10000")
    return (amount_minor * rate_bps + MAX_BPS_RATE // 2) // MAX_BPS_RATE
