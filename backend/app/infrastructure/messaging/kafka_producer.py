
from confluent_kafka import Producer

from app.core.config import get_settings


class KafkaProducerClient:
    def __init__(self):
        settings = get_settings()

        self.producer = Producer(
            {
                "bootstrap.servers": settings.kafka_bootstrap_servers
            }
        )

    def publish(
        self,
        topic: str,
        key: str,
        value: str,
        timeout: float = 10.0,
    ) -> None:
        delivery_result = {}

        def delivery_callback(error, message):
            delivery_result["error"] = error

        self.producer.produce(
            topic=topic,
            key=key.encode("utf-8"),
            value=value.encode("utf-8"),
            callback=delivery_callback,
        )

        remaining_messages = self.producer.flush(timeout)

        if remaining_messages > 0:
            raise TimeoutError(
                "Kafka message delivery timed out."
            )

        if delivery_result.get("error") is not None:
            raise RuntimeError(
                f"Kafka delivery failed: {delivery_result['error']}"
            )
