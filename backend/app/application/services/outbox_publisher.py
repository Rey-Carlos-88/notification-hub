
from datetime import datetime, timedelta, timezone

from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.infrastructure.messaging.kafka_producer import KafkaProducerClient


class OutboxPublisher:
    """
    Publishes pending Outbox messages to Kafka.
    """

    def __init__(
        self,
        unit_of_work_factory=SqlAlchemyUnitOfWork,
        kafka_producer=None,
        batch_size: int = 10,
        lock_duration_seconds: int = 60,
        max_attempts: int = 4,
    ):
        self.unit_of_work_factory = unit_of_work_factory
        self.kafka_producer = kafka_producer or KafkaProducerClient()
        self.batch_size = batch_size
        self.lock_duration_seconds = lock_duration_seconds
        self.max_attempts = max_attempts

    def publish_pending_messages(
        self,
        outbox_id: int | None = None,
    ) -> dict[str, int]:
        """
        Claims pending messages and publishes them to Kafka.
        """

        with self.unit_of_work_factory() as uow:
            messages = uow.outbox_messages.claim_pending_messages(
                batch_size=self.batch_size,
                lock_duration_seconds=self.lock_duration_seconds,
                outbox_id=outbox_id,
            )

            claimed_messages = [
                {
                    "outbox_id": message.outbox_id,
                    "message_id": message.message_id,
                    "topic": message.destination_topic,
                    "key": message.message_key,
                    "value": message.event_payload_json,
                    "lock_token": message.lock_token,
                    "attempt_count": message.attempt_count,
                }
                for message in messages
            ]

        published = 0
        failed = 0
        retry_scheduled = 0

        for message in claimed_messages:
            try:
                self.kafka_producer.publish(
                    topic=message["topic"],
                    key=message["key"],
                    value=message["value"],
                )

                with self.unit_of_work_factory() as uow:
                    updated = uow.outbox_messages.mark_as_published(
                        outbox_id=message["outbox_id"],
                        lock_token=message["lock_token"],
                    )

                if updated:
                    published += 1

            except Exception as exc:
                error_message = str(exc)[:1000]

                with self.unit_of_work_factory() as uow:
                    if message["attempt_count"] >= self.max_attempts:
                        updated = uow.outbox_messages.mark_as_failed(
                            outbox_id=message["outbox_id"],
                            lock_token=message["lock_token"],
                            error_message=error_message,
                        )

                        if updated:
                            failed += 1

                    else:
                        delay_seconds = min(
                            2 ** message["attempt_count"],
                            300,
                        )

                        next_attempt = (
                            datetime.now(timezone.utc)
                            + timedelta(seconds=delay_seconds)
                        ).replace(tzinfo=None)

                        updated = uow.outbox_messages.schedule_retry(
                            outbox_id=message["outbox_id"],
                            lock_token=message["lock_token"],
                            next_attempt_at_utc=next_attempt,
                            error_message=error_message,
                        )

                        if updated:
                            retry_scheduled += 1

        return {
            "claimed": len(claimed_messages),
            "published": published,
            "failed": failed,
            "retry_scheduled": retry_scheduled,
        }
