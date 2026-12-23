
from app.infrastructure.database.database import SessionLocal

from app.infrastructure.repositories.notification_repository import (
    NotificationRepository,
)

from app.infrastructure.repositories.notification_channel_repository import (
    NotificationChannelRepository,
)

from app.infrastructure.repositories.outbox_message_repository import (
    OutboxMessageRepository,
)


class SqlAlchemyUnitOfWork:
    """
    Manages a single database transaction
    across multiple repositories.
    """

    def __init__(self):
        self.session = None

    def __enter__(self):
        self.session = SessionLocal()

        try:
            self.notifications = NotificationRepository(
                self.session
            )

            self.notification_channels = (
                NotificationChannelRepository(self.session)
            )

            self.outbox_messages = OutboxMessageRepository(
                self.session
            )

            return self

        except Exception:
            self.session.close()
            raise

    def commit(self):
        self.session.commit()

    def rollback(self):
        self.session.rollback()

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            if exc_type is not None:
                self.session.rollback()
            else:
                try:
                    self.session.commit()
                except Exception:
                    self.session.rollback()
                    raise

        finally:
            self.session.close()

        return False
