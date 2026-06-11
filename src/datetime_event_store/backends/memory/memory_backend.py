from datetime import datetime
from typing import Optional

from datetime_event_store.schemas import Event, EventType


class InMemoryBackend:
    def __init__(self) -> None:
        self._events: list[Event] = []

    def store_event(self, event: Event) -> None:
        self._events.append(event)

    def store_events(self, events: list[Event]) -> None:
        self._events.extend(events)

    def get_events(
        self,
        start: datetime,
        end: datetime,
        event_type: Optional[EventType] = None,
        limit: Optional[int] = 20,
        offset: Optional[int] = 0,
    ) -> list[Event]:
        filtered = [
            event
            for event in self._events
            if start <= event.at < end
            and (event_type is None or event.event_type == event_type)
        ]
        end_index = offset + limit if limit is not None else None
        return filtered[offset:end_index]
