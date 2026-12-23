
from datetime import datetime, timedelta
from uuid import uuid4
from unittest.mock import MagicMock

from app.application.services.outbox_publisher import OutboxPublisher


def create_outbox_message(
    outbox_id=1,
    attempt_count=1,
    lock_token=None,
):
    return MagicMock(
        outbox_id=outbox_id,
        message_id=uuid4(),
        destination_topic="notifications.dispatch",
        message_key="test-event-001",
        event_payload_json='{"event_id":"test-event-001"}',
        lock_token=lock_token or uuid4(),
        attempt_count=attempt_count,
    )


def create_unit_of_work_factory(messages=None):
    uow = MagicMock()
    uow.outbox_messages.claim_pending_messages.return_value = (
        messages or []
    )

    factory = MagicMock()
    factory.return_value.__enter__.return_value = uow

    return factory, uow


def test_publish_pending_messages_success():
    message = create_outbox_message(attempt_count=1)

    factory, uow = create_unit_of_work_factory([message])
    kafka = MagicMock()

    publisher = OutboxPublisher(
        unit_of_work_factory=factory,
        kafka_producer=kafka,
    )

    uow.outbox_messages.mark_as_published.return_value = True

    result = publisher.publish_pending_messages()

    kafka.publish.assert_called_once_with(
        topic="notifications.dispatch",
        key="test-event-001",
        value='{"event_id":"test-event-001"}',
    )

    uow.outbox_messages.mark_as_published.assert_called_once_with(
        outbox_id=message.outbox_id,
        lock_token=message.lock_token,
    )

    assert result == {
        "claimed": 1,
        "published": 1,
        "failed": 0,
        "retry_scheduled": 0,
    }


def test_publish_pending_messages_schedules_retry():
    message = create_outbox_message(attempt_count=1)

    factory, uow = create_unit_of_work_factory([message])
    kafka = MagicMock()
    kafka.publish.side_effect = RuntimeError("Kafka unavailable")

    uow.outbox_messages.schedule_retry.return_value = True

    publisher = OutboxPublisher(
        unit_of_work_factory=factory,
        kafka_producer=kafka,
    )

    result = publisher.publish_pending_messages()

    uow.outbox_messages.schedule_retry.assert_called_once()

    retry_call = (
        uow.outbox_messages.schedule_retry.call_args.kwargs
    )

    assert retry_call["outbox_id"] == message.outbox_id
    assert retry_call["lock_token"] == message.lock_token
    assert retry_call["error_message"] == "Kafka unavailable"
    assert isinstance(
        retry_call["next_attempt_at_utc"],
        datetime,
    )

    assert result == {
        "claimed": 1,
        "published": 0,
        "failed": 0,
        "retry_scheduled": 1,
    }


def test_publish_pending_messages_marks_failed_after_max_attempts():
    message = create_outbox_message(attempt_count=4)

    factory, uow = create_unit_of_work_factory([message])
    kafka = MagicMock()
    kafka.publish.side_effect = RuntimeError("Kafka unavailable")

    uow.outbox_messages.mark_as_failed.return_value = True

    publisher = OutboxPublisher(
        unit_of_work_factory=factory,
        kafka_producer=kafka,
        max_attempts=4,
    )

    result = publisher.publish_pending_messages()

    uow.outbox_messages.mark_as_failed.assert_called_once_with(
        outbox_id=message.outbox_id,
        lock_token=message.lock_token,
        error_message="Kafka unavailable",
    )

    assert result == {
        "claimed": 1,
        "published": 0,
        "failed": 1,
        "retry_scheduled": 0,
    }


def test_publish_pending_messages_does_not_update_without_valid_lock():
    message = create_outbox_message(attempt_count=1)

    factory, uow = create_unit_of_work_factory([message])
    kafka = MagicMock()

    uow.outbox_messages.mark_as_published.return_value = False

    publisher = OutboxPublisher(
        unit_of_work_factory=factory,
        kafka_producer=kafka,
    )

    result = publisher.publish_pending_messages()

    assert result == {
        "claimed": 1,
        "published": 0,
        "failed": 0,
        "retry_scheduled": 0,
    }

    uow.outbox_messages.mark_as_published.assert_called_once()
