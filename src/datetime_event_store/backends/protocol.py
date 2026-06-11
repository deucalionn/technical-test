from datetime import datetime
from typing import Optional, Protocol

from datetime_event_store.schemas import Event, EventType


class Backend(Protocol):
    def store_event(self, event: Event) -> None: ...
    """Store an event in the backend."""

    def store_events(self, events: list[Event]) -> None: ...
    """Store a list of events in the backend."""
    
    def get_events(
        self,
        start: datetime,
        end: datetime,
        event_type: Optional[EventType] = None,
        limit: Optional[int] = 20,
        offset: Optional[int] = 0,
    ) -> list[Event]: ...
    """Get events from the backend."""

