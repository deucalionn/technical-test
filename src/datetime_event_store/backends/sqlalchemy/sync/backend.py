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
    """SQLAlchemy-backed persistent storage for SQL databases.

    Works with any relational database supported by the given engine (SQLite,
    PostgreSQL, etc.). For this test, tables are created on startup via
    ``create_all``. In production, the app would own the SQLAlchemy model
    (mixin + Alembic) and this backend would not run DDL.
    """

    def __init__(
        self,
        engine: Engine | str,
        batch_size: int = 2000,
    ) -> None:
        """Configure the backend.

        Args:
            engine: SQLAlchemy engine or database URL string.
            batch_size: Number of events inserted per transaction in ``store_events``.
        """
        self._engine = create_engine(engine) if isinstance(engine, str) else engine
        self._batch_size = batch_size
        self._session_factory = sessionmaker(
            bind=self._engine,
            expire_on_commit=False,
        )
        Base.metadata.create_all(self._engine, checkfirst=True)

    def store_event(self, event: Event) -> None:
        """Persist a single event."""
        self.store_events([event])

    def store_events(self, events: list[Event]) -> None:
        """Persist multiple events in batches of ``batch_size``."""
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
        """Return events in ``[start, end)``, optionally filtered and paginated.

        Args:
            start: Inclusive lower bound.
            end: Exclusive upper bound.
            event_type: When set, only return events of this type.
            limit: Maximum number of events to return. ``None`` for no limit.
            offset: Number of matching events to skip (pagination).

        Returns:
            Events ordered by ``at`` then ``id`` ascending.
        """
        with self._session_factory() as session:
            return fetch_events(session, start, end, event_type, limit, offset)

    def count_events(self) -> int:
        """Return the total number of events stored in the database."""
        with self._session_factory() as session:
            return count_events(session)

    def seed_events(self, *events: Event) -> None:
        """Insert events without going through the public store API.

        Intended for tests only.
        """
        with self._session_factory() as session:
            bulk_insert_events(session, list(events))
            session.commit()
