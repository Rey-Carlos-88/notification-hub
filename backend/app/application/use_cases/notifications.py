
from __future__ import annotations

import hashlib
import json

from uuid import UUID, uuid4

from app.infrastructure.database.models import (
    Notification,
    NotificationChannel as NotificationChannelModel,
    OutboxMessage,
)

from app.infrastructure.database.unit_of_work import (
    SqlAlchemyUnitOfWork,
)

from app.schemas.notification import NotificationDispatchRequest


class DuplicateNotificationEventError(Exception):
    """Raised when an event ID has already been registered."""


class NotificationUseCase:
    """
    Coordinates notification creation and transactional outbox persistence.
    """

    OUTBOX_MESSAGE_TYPE = "notification.dispatch.requested"
    OUTBOX_DESTINATION = "notifications.dispatch"

    def __init__(self, unit_of_work_factory=SqlAlchemyUnitOfWork):
        self.unit_of_work_factory = unit_of_work_factory

    @staticmethod
    def _serialize(data: dict) -> str:
        return json.dumps(
            data,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    @classmethod
    def _calculate_request_hash(
        cls,
        request: NotificationDispatchRequest,
    ) -> bytes:
        request_data = request.model_dump(mode="json")

        serialized = cls._serialize(request_data)

        return hashlib.sha256(
            serialized.encode("utf-8")
        ).digest()

    def dispatch(
        self,
        request: NotificationDispatchRequest,
    ) -> UUID:
        """
        Persists the notification, channels and outbox event
        within one database transaction.
        """

        notification_id = uuid4()
        request_hash = self._calculate_request_hash(request)

        payload_json = self._serialize(request.payload)

        metadata_json = (
            self._serialize(
                request.metadata.model_dump(mode="json")
            )
            if request.metadata
            else None
        )

        correlation_id = (
            request.metadata.correlation_id
            if request.metadata
            else None
        )

        event_payload = {
            "notification_id": str(notification_id),
            "event_id": str(request.event_id),
            "event_type": request.event_type,
            "channels": [
                channel.value for channel in request.channels
            ],
            "payload": request.payload,
            "metadata": (
                request.metadata.model_dump(mode="json")
                if request.metadata
                else None
            ),
        }

        event_payload_json = self._serialize(event_payload)

        with self.unit_of_work_factory() as uow:

            existing_notification = (
                uow.notifications.get_by_event_id(request.event_id)
            )

            if existing_notification is not None:
                raise DuplicateNotificationEventError(
                    f"Event {request.event_id} already exists."
                )

            notification = Notification(
                notification_id=notification_id,
                event_id=request.event_id,
                event_type=request.event_type,
                payload_json=payload_json,
                metadata_json=metadata_json,
                request_hash=request_hash,
                correlation_id=correlation_id,
                status="accepted",
            )

            uow.notifications.add(notification)

            for channel in request.channels:

                channel_record = NotificationChannelModel(
                    notification_id=notification_id,
                    channel_name=channel.value,
                    status="pending",
                    max_attempts=4,
                    attempt_count=0,
                )

                uow.notification_channels.add(channel_record)

            outbox_message = OutboxMessage(
                notification_id=notification_id,
                message_id=uuid4(),
                message_type=self.OUTBOX_MESSAGE_TYPE,
                destination_topic=self.OUTBOX_DESTINATION,
                message_key=str(request.event_id),
                event_payload_json=event_payload_json,
                status="pending",
                attempt_count=0,
            )

            uow.outbox_messages.add(outbox_message)

        return notification_id
