from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """SQLAlchemy declarative base for event storage models."""


class EventRow(Base):
    """ORM mapping for the ``events`` table.

    The ``data`` column stores the event payload as a JSON string.
    ``event_type`` stores the string value of the ``EventType`` enum.
    """

    __tablename__ = "events"
    __table_args__ = (Index("idx_events_at", "at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    data: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
