from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.database.models import NotificationChannel


class NotificationChannelRepository:
    """
    Repository responsible for NotificationChannel persistence.
    """

    def __init__(self, db: Session):
        self.db = db

    def add(
        self,
        channel: NotificationChannel,
    ) -> NotificationChannel:
        """
        Adds a notification channel to the current transaction.
        """

        self.db.add(channel)
        self.db.flush()

        return channel

    def get_by_id(
        self,
        channel_id: int,
    ) -> NotificationChannel | None:
        """
        Retrieves a channel by its primary key.
        """

        statement = select(NotificationChannel).where(
            NotificationChannel.channel_id == channel_id
        )

        return self.db.scalar(statement)

    def get_by_notification_id(
        self,
        notification_id: UUID,
    ) -> list[NotificationChannel]:
        """
        Retrieves all channels associated with a notification.
        """

        statement = (
            select(NotificationChannel)
            .where(
                NotificationChannel.notification_id == notification_id
            )
            .order_by(NotificationChannel.channel_id.asc())
        )

        return list(self.db.scalars(statement).all())

    def get_by_notification_and_name(
        self,
        notification_id: UUID,
        channel_name: str,
    ) -> NotificationChannel | None:
        """
        Retrieves a channel by notification ID and channel name.
        """

        statement = select(NotificationChannel).where(
            NotificationChannel.notification_id == notification_id,
            NotificationChannel.channel_name == channel_name,
        )

        return self.db.scalar(statement)

    def update(
        self,
        channel: NotificationChannel,
    ) -> NotificationChannel:
        """
        Updates a notification channel in the current transaction.
        """

        self.db.add(channel)
        self.db.flush()

        return channel