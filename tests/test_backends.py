from datetime import datetime, timedelta

from datetime_event_store.backends import InMemoryBackend, SqlAlchemyBackend
from datetime_event_store.schemas import Event, EventType

from helpers import seed_sqlalchemy


class TestInMemoryBackend:
    def test_store(self, memory_backend: InMemoryBackend, sample_event: Event):
        memory_backend.store_event(sample_event)

        assert memory_backend._events == [sample_event]

    def test_get_events(self, memory_backend: InMemoryBackend, sample_event: Event):
        memory_backend._events.append(sample_event)

        events = memory_backend.get_events(
            sample_event.at - timedelta(seconds=1),
            sample_event.at + timedelta(seconds=1),
        )
        assert events == [sample_event]

    def test_get_events_with_event_type(
        self, memory_backend: InMemoryBackend, sample_event: Event
    ):
        memory_backend._events.append(sample_event)

        events = memory_backend.get_events(
            sample_event.at - timedelta(seconds=1),
            sample_event.at + timedelta(seconds=1),
            sample_event.event_type,
        )
        assert events == [sample_event]

    def test_get_events_with_start_and_end(self, memory_backend: InMemoryBackend):
        start = datetime(2018, 1, 1)
        end = datetime(2018, 2, 1)
        memory_backend._events.append(
            Event(at=start, data={"boundary": "start"}, event_type=EventType.GENERIC)
        )
        memory_backend._events.append(
            Event(at=end, data={"boundary": "end"}, event_type=EventType.GENERIC)
        )

        events = memory_backend.get_events(start=start, end=end)

        assert len(events) == 1
        assert events[0].data["boundary"] == "start"

    def test_get_events_with_start_and_end_and_event_type(
        self, memory_backend: InMemoryBackend, sample_event: Event
    ):
        event = sample_event
        event2 = Event(
            at=event.at,
            data={"event_number": 2},
            event_type=EventType.AUTHENTICATION,
        )
        memory_backend._events.append(event)
        memory_backend._events.append(event2)

        events = memory_backend.get_events(
            event.at - timedelta(seconds=1),
            event.at + timedelta(seconds=1),
            event2.event_type,
        )
        assert events == [event2]

    def test_store_events(self, memory_backend: InMemoryBackend, sample_event: Event):
        event2 = Event(
            at=sample_event.at,
            data={"event_number": 2},
            event_type=EventType.AUTHENTICATION,
        )

        memory_backend.store_events([sample_event, event2])

        assert memory_backend._events == [sample_event, event2]

    def test_get_events_respects_limit_and_offset(
        self, memory_backend: InMemoryBackend,
    ):
        at = datetime(2018, 1, 15)
        events = [
            Event(at=at, data={"index": 0}, event_type=EventType.GENERIC),
            Event(at=at, data={"index": 1}, event_type=EventType.GENERIC),
            Event(at=at, data={"index": 2}, event_type=EventType.GENERIC),
        ]
        memory_backend._events.extend(events)

        page = memory_backend.get_events(
            start=datetime(2018, 1, 1),
            end=datetime(2018, 2, 1),
            limit=2,
            offset=1,
        )

        assert page == events[1:3]


class TestSqlAlchemyBackend:
    def test_store(
        self, sqlalchemy_backend: SqlAlchemyBackend, sample_event: Event
    ):
        sqlalchemy_backend.store_event(sample_event)

        assert sqlalchemy_backend.count_events() == 1

    def test_get_events(
        self, sqlalchemy_backend: SqlAlchemyBackend, sample_event: Event
    ):
        seed_sqlalchemy(sqlalchemy_backend, sample_event)

        events = sqlalchemy_backend.get_events(
            sample_event.at - timedelta(seconds=1),
            sample_event.at + timedelta(seconds=1),
        )
        assert events == [sample_event]

    def test_get_events_with_event_type(
        self, sqlalchemy_backend: SqlAlchemyBackend, sample_event: Event
    ):
        seed_sqlalchemy(sqlalchemy_backend, sample_event)

        events = sqlalchemy_backend.get_events(
            sample_event.at - timedelta(seconds=1),
            sample_event.at + timedelta(seconds=1),
            sample_event.event_type,
        )
        assert events == [sample_event]

    def test_get_events_with_start_and_end(
        self, sqlalchemy_backend: SqlAlchemyBackend,
    ):
        start = datetime(2018, 1, 1)
        end = datetime(2018, 2, 1)
        seed_sqlalchemy(
            sqlalchemy_backend,
            Event(at=start, data={"boundary": "start"}, event_type=EventType.GENERIC),
            Event(at=end, data={"boundary": "end"}, event_type=EventType.GENERIC),
        )

        events = sqlalchemy_backend.get_events(start=start, end=end)

        assert len(events) == 1
        assert events[0].data["boundary"] == "start"

    def test_get_events_with_start_and_end_and_event_type(
        self, sqlalchemy_backend: SqlAlchemyBackend, sample_event: Event
    ):
        event = sample_event
        event2 = Event(
            at=event.at,
            data={"event_number": 2},
            event_type=EventType.AUTHENTICATION,
        )
        seed_sqlalchemy(sqlalchemy_backend, event, event2)

        events = sqlalchemy_backend.get_events(
            event.at - timedelta(seconds=1),
            event.at + timedelta(seconds=1),
            event2.event_type,
        )
        assert events == [event2]

    def test_store_events(
        self, sqlalchemy_backend: SqlAlchemyBackend, sample_event: Event
    ):
        event2 = Event(
            at=sample_event.at,
            data={"event_number": 2},
            event_type=EventType.AUTHENTICATION,
        )

        sqlalchemy_backend.store_events([sample_event, event2])

        assert sqlalchemy_backend.count_events() == 2

    def test_get_events_respects_limit_and_offset(
        self, sqlalchemy_backend: SqlAlchemyBackend,
    ):
        at = datetime(2018, 1, 15)
        events = [
            Event(at=at, data={"index": 0}, event_type=EventType.GENERIC),
            Event(at=at, data={"index": 1}, event_type=EventType.GENERIC),
            Event(at=at, data={"index": 2}, event_type=EventType.GENERIC),
        ]
        seed_sqlalchemy(sqlalchemy_backend, *events)

        page = sqlalchemy_backend.get_events(
            start=datetime(2018, 1, 1),
            end=datetime(2018, 2, 1),
            limit=2,
            offset=1,
        )

        assert page == events[1:3]
