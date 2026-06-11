import pytest
from datetime import datetime

from datetime_event_store.backends import InMemoryBackend, SqlAlchemyBackend
from datetime_event_store.schemas import Event, EventType


@pytest.fixture
def sample_event() -> Event:
    return Event(
        at=datetime(2018, 1, 15, 12, 0, 0),
        data={"event_number": 1},
        event_type=EventType.GENERIC,
    )


@pytest.fixture
def memory_backend() -> InMemoryBackend:
    return InMemoryBackend()


@pytest.fixture
def sqlalchemy_backend(tmp_path) -> SqlAlchemyBackend:
    database_url = f"sqlite:///{tmp_path / 'test.db'}"
    return SqlAlchemyBackend(database_url)
