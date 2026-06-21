# shared/application/ports/__init__.py
from .clock_protocol import ClockProtocol
from .event_outbox import EventOutbox

__all__ = ["ClockProtocol", "EventOutbox"]
