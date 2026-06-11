import json
from datetime import datetime

from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from datetime_event_store.backends.sqlalchemy.models import EventRow
from datetime_event_store.schemas import Event, EventType


def event_to_row(event: Event) -> dict:
    """Serialize an ``Event`` for bulk insert into ``EventRow``.

    Args:
        event: Event to persist.

    Returns:
        Dict with keys ``at``, ``data`` (JSON string), and ``event_type``.
    """
    return {
        "at": event.at,
        "data": json.dumps(event.data),
        "event_type": event.event_type.value,
    }


def row_to_event(row: EventRow) -> Event:
    """Deserialize an ``EventRow`` into an ``Event``.

    Args:
        row: Database row to convert.

    Returns:
        Domain event with parsed JSON payload.
    """
    return Event(
        at=row.at,
        data=json.loads(row.data),
        event_type=EventType(row.event_type),
    )


def build_get_events_query(
    start: datetime,
    end: datetime,
    event_type: EventType | None,
    limit: int | None,
    offset: int | None,
):
    """Build a SELECT for events in ``[start, end)``.

    Results are ordered by ``at`` then ``id`` ascending. Optional ``limit`` and
    ``offset`` apply after filtering.
    """
    stmt = (
        select(EventRow)
        .where(EventRow.at >= start, EventRow.at < end)
        .order_by(EventRow.at.asc(), EventRow.id.asc())
    )

    if event_type is not None:
        stmt = stmt.where(EventRow.event_type == event_type.value)

    if limit is not None:
        stmt = stmt.limit(limit)

    if offset is not None:
        stmt = stmt.offset(offset)

    return stmt


def bulk_insert_events(session: Session, events: list[Event]) -> None:
    """Insert events in a single statement. No-op when ``events`` is empty."""
    if not events:
        return
    session.execute(insert(EventRow), [event_to_row(event) for event in events])


def fetch_events(
    session: Session,
    start: datetime,
    end: datetime,
    event_type: EventType | None,
    limit: int | None,
    offset: int | None,
) -> list[Event]:
    """Load events from the database and map them to ``Event`` instances."""
    rows = session.scalars(
        build_get_events_query(start, end, event_type, limit, offset)
    ).all()
    return [row_to_event(row) for row in rows]


def count_events(session: Session) -> int:
    """Return the total row count in the ``events`` table."""
    return session.scalar(select(func.count()).select_from(EventRow)) or 0
