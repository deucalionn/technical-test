from pydantic import BaseModel
from datetime import datetime
from enum import Enum


class EventType(str, Enum):
    AUTHENTICATION = "authentication"
    FIREWALL = "firewall"
    EDR = "edr"
    GENERIC = "generic"

class Event(BaseModel):
    at: datetime
    data: dict
    event_type: EventType
