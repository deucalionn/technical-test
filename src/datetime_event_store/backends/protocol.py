from datetime import datetime
from typing import Optional, Protocol

from datetime_event_store.schemas import Event, EventType


class Backend(Protocol):
    """Contract for event storage backends.

    Implement this protocol to plug a custom storage layer into
    ``DatetimeEventStore``.
    """

    def store_event(self, event: Event) -> None:
        """Persist a single event."""
        ...

    def store_events(self, events: list[Event]) -> None:
        """Persist multiple events."""
        ...

    def get_events(
        self,
        start: datetime,
        end: datetime,
        event_type: Optional[EventType] = None,
        limit: Optional[int] = 20,
        offset: Optional[int] = 0,
    ) -> list[Event]:
        """Return events in ``[start, end)``, optionally filtered and paginated.

        Args:
            start: Inclusive lower bound.
            end: Exclusive upper bound.
            event_type: When set, only return events of this type.
            limit: Maximum number of events to return. ``None`` for no limit.
            offset: Number of matching events to skip (pagination).

        Returns:
            Events ordered by ``at`` ascending.
        """
        ...
