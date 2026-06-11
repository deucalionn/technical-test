from datetime_event_store.backends import SqlAlchemyBackend
from datetime_event_store.schemas import Event


def seed_sqlalchemy(backend: SqlAlchemyBackend, *events: Event) -> None:
    backend.seed_events(*events)
