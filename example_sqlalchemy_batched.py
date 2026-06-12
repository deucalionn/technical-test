import datetime
import random

from datetime_event_store import DatetimeEventStore, Event, EventType, SqlAlchemyBackend

store = DatetimeEventStore(
    backend=SqlAlchemyBackend("sqlite:///events_batched.db", batch_size=2000),
)

start_ts = int(datetime.datetime(2000, 1, 1).timestamp())
end_ts = int(datetime.datetime(2020, 1, 1).timestamp())

events = [
    Event(
        at=datetime.datetime.fromtimestamp(random.randint(start_ts, end_ts)),
        data={"event_number": i},
        event_type=random.choice(list(EventType)),
    )
    for i in range(10000)
]
store.store_events(events)

for event in store.get_events(
    start=datetime.datetime(year=2018, month=1, day=1),
    end=datetime.datetime(year=2018, month=2, day=1),
):
    print(event)
