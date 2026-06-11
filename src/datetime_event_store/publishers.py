from typing import Protocol
from datetime_event_store.schemas import Event

class Publisher(Protocol):
    def publish(self, event: Event) -> None:
        """Publish an event."""
        pass


class RabbitMQPublisher:
    def __init__(self, rabbitmq_url: str) -> None:
        """Initialize the RabbitMQ connection."""
        self._rabbitmq_url = rabbitmq_url
        pass

    def publish(self, event: Event) -> None:
        """Publish an event to the RabbitMQ queue."""
        pass