from datetime import datetime
from typing import Optional

from datetime_event_store.backends.protocol import Backend
from datetime_event_store.publishers import Publisher
from datetime_event_store.schemas import Event, EventType


class DatetimeEventStore:
    def __init__(self, backend: Backend, publisher: Optional[Publisher] = None):
        self.backend = backend
        self.publisher = publisher

    def store_event(self, event: Event) -> None:
        self.backend.store_event(event)
        if self.publisher:
            self.publisher.publish(event)

    def store_events(self, events: list[Event]) -> None:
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
        return self.backend.get_events(
            start, end, event_type, limit=limit, offset=offset
        )
