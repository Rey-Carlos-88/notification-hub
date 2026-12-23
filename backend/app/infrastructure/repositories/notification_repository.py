from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.database.models import Notification


class NotificationRepository:
    """
    Repository responsible for Notification persistence.
    """

    def __init__(self, db: Session):
        self.db = db

    def add(self, notification: Notification) -> Notification:
        """
        Adds a notification to the current database transaction.
        """

        self.db.add(notification)
        self.db.flush()

        return notification

    def get_by_id(
        self,
        notification_id: UUID,
    ) -> Notification | None:
        """
        Retrieves a notification by its primary key.
        """

        statement = select(Notification).where(
            Notification.notification_id == notification_id
        )

        return self.db.scalar(statement)

    def get_by_event_id(
        self,
        event_id: UUID,
    ) -> Notification | None:
        """
        Retrieves a notification using its unique event ID.
        """

        statement = select(Notification).where(
            Notification.event_id == event_id
        )

        return self.db.scalar(statement)

    def get_all(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Notification]:
        """
        Retrieves notifications with pagination.
        """

        statement = (
            select(Notification)
            .order_by(Notification.created_at_utc.desc())
            .offset(offset)
            .limit(limit)
        )

        return list(self.db.scalars(statement).all())

    def exists_by_event_id(self, event_id: UUID) -> bool:
        """
        Checks whether an event has already been registered.
        """

        statement = select(Notification.notification_id).where(
            Notification.event_id == event_id
        )

        return self.db.scalar(statement) is not None

    def update(self, notification: Notification) -> Notification:
        """
        Updates a notification in the current transaction.
        """

        self.db.add(notification)
        self.db.flush()

        return notification