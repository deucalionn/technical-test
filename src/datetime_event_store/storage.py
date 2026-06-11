from datetime import datetime
from typing import Optional

from datetime_event_store.backends.protocol import Backend
from datetime_event_store.publishers import Publisher
from datetime_event_store.schemas import Event, EventType


class DatetimeEventStore:
    """Store and retrieve timestamped events via a pluggable backend.

    An optional publisher is notified after each successful write. Events are
    always persisted before they are published.

    Args:
        backend: Storage implementation (required).
        publisher: Optional downstream notifier (e.g. message broker).
    """

    def __init__(self, backend: Backend, publisher: Optional[Publisher] = None):
        self.backend = backend
        self.publisher = publisher

    def store_event(self, event: Event) -> None:
        """Persist a single event, then publish it if a publisher is configured."""
        self.backend.store_event(event)
        if self.publisher:
            self.publisher.publish(event)

    def store_events(self, events: list[Event]) -> None:
        """Persist multiple events, then publish each one if a publisher is configured."""
        self.backend.store_events(events)
        if self.publisher:
            for event in events:
                self.publisher.publish(event)

    def get_events(
        self,
        start: datetime,
        end: datetime,
        event_type: Optional[EventType] = None,
        limit: Optional[int] = 20,
        offset: Optional[int] = 0,
    ) -> list[Event]:
        """Return events whose timestamp falls in ``[start, end)``.

        Args:
            start: Inclusive lower bound.
            end: Exclusive upper bound.
            event_type: When set, only return events of this type.
            limit: Maximum number of events to return. ``None`` for no limit.
            offset: Number of matching events to skip (pagination).

        Returns:
            Events ordered by ``at`` ascending.
        """
        return self.backend.get_events(
            start, end, event_type, limit=limit, offset=offset
        )
