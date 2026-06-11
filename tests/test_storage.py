from datetime import datetime
from unittest.mock import MagicMock

from datetime_event_store.backends import InMemoryBackend
from datetime_event_store.schemas import Event, EventType
from datetime_event_store.storage import DatetimeEventStore


class TestDatetimeEventStore:
    def test_store_event_delegates_to_backend(self, sample_event: Event):
        backend = MagicMock()
        store = DatetimeEventStore(backend=backend)

        store.store_event(sample_event)

        backend.store_event.assert_called_once_with(sample_event)

    def test_get_events_delegates_to_backend(self, sample_event: Event):
        backend = MagicMock()
        backend.get_events.return_value = [sample_event]
        store = DatetimeEventStore(backend=backend)
        start = datetime(2018, 1, 1)
        end = datetime(2018, 2, 1)

        events = store.get_events(start, end, EventType.GENERIC)

        backend.get_events.assert_called_once_with(
            start, end, EventType.GENERIC, limit=20, offset=0
        )
        assert events == [sample_event]

    def test_store_events_delegates_to_backend(self, sample_event: Event):
        backend = MagicMock()
        store = DatetimeEventStore(backend=backend)
        events = [sample_event]

        store.store_events(events)

        backend.store_events.assert_called_once_with(events)

    def test_store_events_calls_publisher_for_each_event(self, sample_event: Event):
        backend = MagicMock()
        publisher = MagicMock()
        store = DatetimeEventStore(backend=backend, publisher=publisher)
        event2 = Event(
            at=sample_event.at,
            data={"event_number": 2},
            event_type=EventType.AUTHENTICATION,
        )
        events = [sample_event, event2]

        store.store_events(events)

        backend.store_events.assert_called_once_with(events)
        assert publisher.publish.call_count == 2
        publisher.publish.assert_any_call(sample_event)
        publisher.publish.assert_any_call(event2)

    def test_get_events_passes_limit_and_offset(self, sample_event: Event):
        backend = MagicMock()
        backend.get_events.return_value = [sample_event]
        store = DatetimeEventStore(backend=backend)
        start = datetime(2018, 1, 1)
        end = datetime(2018, 2, 1)

        store.get_events(start, end, limit=5, offset=10)

        backend.get_events.assert_called_once_with(
            start, end, None, limit=5, offset=10
        )
        backend = MagicMock()
        publisher = MagicMock()
        store = DatetimeEventStore(backend=backend, publisher=publisher)

        store.store_event(sample_event)

        backend.store_event.assert_called_once_with(sample_event)
        publisher.publish.assert_called_once_with(sample_event)

    def test_store_event_skips_publisher_when_none(self, sample_event: Event):
        backend = MagicMock()
        store = DatetimeEventStore(backend=backend)

        store.store_event(sample_event)

        backend.store_event.assert_called_once_with(sample_event)

    def test_store_event_persists_before_publish(self, sample_event: Event):
        backend = MagicMock()
        publisher = MagicMock()
        store = DatetimeEventStore(backend=backend, publisher=publisher)

        store.store_event(sample_event)

        assert backend.store_event.call_count == 1
        assert publisher.publish.call_count == 1
        assert backend.method_calls[0][0] == "store_event"
        assert publisher.method_calls[0][0] == "publish"

    def test_store_and_get_events_integration(
        self, sample_event: Event, memory_backend: InMemoryBackend
    ):
        store = DatetimeEventStore(backend=memory_backend)

        store.store_event(sample_event)
        events = store.get_events(
            start=datetime(2018, 1, 1),
            end=datetime(2018, 2, 1),
        )

        assert events == [sample_event]
