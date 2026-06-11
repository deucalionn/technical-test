from datetime import datetime
from typing import Optional

from datetime_event_store.schemas import Event, EventType


class InMemoryBackend:
    """In-process event storage backed by a Python list.

    Suitable for tests and local development. Data is lost when the process
    exits.
    """

    def __init__(self) -> None:
        self._events: list[Event] = []

    def store_event(self, event: Event) -> None:
        """Append a single event to the in-memory list."""
        self._events.append(event)

    def store_events(self, events: list[Event]) -> None:
        """Append multiple events to the in-memory list."""
        self._events.extend(events)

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
            Events in insertion order among those matching the filters.
        """
        filtered = [
            event
            for event in self._events
            if start <= event.at < end
            and (event_type is None or event.event_type == event_type)
        ]
        end_index = offset + limit if limit is not None else None
        return filtered[offset:end_index]
