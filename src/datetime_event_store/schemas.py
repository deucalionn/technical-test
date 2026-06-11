from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class EventType(str, Enum):
    """Source category for a stored event."""

    AUTHENTICATION = "authentication"
    FIREWALL = "firewall"
    EDR = "edr"
    GENERIC = "generic"


class Event(BaseModel):
    """A timestamped event with a typed payload.

    Attributes:
        at: When the event occurred.
        data: Arbitrary JSON-serializable payload.
        event_type: Category used for filtering in ``get_events``.
    """

    at: datetime
    data: dict
    event_type: EventType
