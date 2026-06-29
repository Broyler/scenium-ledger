# shared/domain/helpers.py

from datetime import datetime


def is_tz_aware(dt: datetime) -> bool:
    """Проверяет, согласован ли с часовым поясом datetime. True если да."""
    return dt.tzinfo is not None and dt.tzinfo.utcoffset(dt) is not None
