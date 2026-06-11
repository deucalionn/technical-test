from datetime import datetime
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker
from datetime_event_store.backends.sqlalchemy.models import Base
from datetime_event_store.backends.sqlalchemy.queries import (
    bulk_insert_events,
    count_events,
    fetch_events,
)
from datetime_event_store.schemas import Event, EventType


class SqlAlchemyBackend:
    def __init__(
        self,
        engine: Engine | str,
        batch_size: int = 2000,
    ) -> None:
        self._engine = create_engine(engine) if isinstance(engine, str) else engine
        self._batch_size = batch_size
        self._session_factory = sessionmaker(
            bind=self._engine,
            expire_on_commit=False,
        )
        Base.metadata.create_all(self._engine, checkfirst=True) # ensure tables are created only if they don't exist

    def store_event(self, event: Event) -> None:
        self.store_events([event])

    def store_events(self, events: list[Event]) -> None:
        for index in range(0, len(events), self._batch_size):
            chunk = events[index : index + self._batch_size]
            with self._session_factory() as session:
                bulk_insert_events(session, chunk)
                session.commit()

    def get_events(
        self,
        start: datetime,
        end: datetime,
        event_type: Optional[EventType] = None,
        limit: Optional[int] = 20,
        offset: Optional[int] = 0,
    ) -> list[Event]:
        with self._session_factory() as session:
            return fetch_events(session, start, end, event_type, limit, offset)

    def count_events(self) -> int:
        with self._session_factory() as session:
            return count_events(session)

    def seed_events(self, *events: Event) -> None:
        with self._session_factory() as session:
            bulk_insert_events(session, list(events))
            session.commit()
