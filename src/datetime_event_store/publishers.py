from typing import Protocol

from datetime_event_store.schemas import Event


class Publisher(Protocol):
    """Contract for notifying downstream systems after an event is stored."""

    def publish(self, event: Event) -> None:
        """Send an event to a downstream consumer."""
        ...


class RabbitMQPublisher:
    """RabbitMQ publisher stub.

    Holds the broker URL but does not connect yet. Replace ``publish`` with a
    real implementation (e.g. pika or aio-pika) when wiring a message broker.

    Args:
        rabbitmq_url: AMQP connection URL.
    """

    def __init__(self, rabbitmq_url: str) -> None:
        self._rabbitmq_url = rabbitmq_url

    def publish(self, event: Event) -> None:
        """Publish an event to RabbitMQ (not implemented)."""
        pass
