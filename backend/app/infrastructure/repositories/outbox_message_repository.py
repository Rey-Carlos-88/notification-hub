
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from app.infrastructure.database.models import OutboxMessage


class OutboxMessageRepository:
    """
    Repository responsible for OutboxMessage persistence.
    """

    def __init__(self, db: Session):
        self.db = db

    def add(self, message: OutboxMessage) -> OutboxMessage:
        self.db.add(message)
        self.db.flush()
        return message

    def get_by_id(self, outbox_id: int) -> OutboxMessage | None:
        statement = select(OutboxMessage).where(
            OutboxMessage.outbox_id == outbox_id
        )
        return self.db.scalar(statement)

    def get_by_message_id(
        self,
        message_id: UUID,
    ) -> OutboxMessage | None:
        statement = select(OutboxMessage).where(
            OutboxMessage.message_id == message_id
        )
        return self.db.scalar(statement)

    def get_by_notification_id(
        self,
        notification_id: UUID,
    ) -> list[OutboxMessage]:
        statement = (
            select(OutboxMessage)
            .where(OutboxMessage.notification_id == notification_id)
            .order_by(OutboxMessage.outbox_id.asc())
        )
        return list(self.db.scalars(statement).all())

    def claim_pending_messages(
        self,
        batch_size: int = 10,
        lock_duration_seconds: int = 60,
        outbox_id: int | None = None,
    ) -> list[OutboxMessage]:
        """
        Atomically claims pending or expired processing messages.
        Optionally filters by a specific Outbox ID.
        """

        if batch_size < 1:
            raise ValueError("batch_size must be greater than zero.")

        if lock_duration_seconds < 1:
            raise ValueError(
                "lock_duration_seconds must be greater than zero."
            )

        lock_token = uuid4()

        statement = text(
            """
            ;WITH PendingMessages AS (
                SELECT TOP (:batch_size) *
                FROM dbo.OutboxMessages WITH (UPDLOCK, READPAST, ROWLOCK)
                WHERE
                    (
                        (
                            Status = 'pending'
                            AND (
                                NextAttemptAtUtc IS NULL
                                OR NextAttemptAtUtc <= SYSUTCDATETIME()
                            )
                        )
                        OR
                        (
                            Status = 'processing'
                            AND LockedUntilUtc <= SYSUTCDATETIME()
                        )
                    )
                    AND (
                        :outbox_id IS NULL
                        OR OutboxId = :outbox_id
                    )
                ORDER BY CreatedAtUtc ASC, OutboxId ASC
            )
            UPDATE PendingMessages
            SET
                Status = 'processing',
                AttemptCount = AttemptCount + 1,
                LockToken = :lock_token,
                LockedUntilUtc = DATEADD(
                    SECOND,
                    :lock_duration_seconds,
                    SYSUTCDATETIME()
                )
            OUTPUT inserted.OutboxId;
            """
        )

        claimed_ids = self.db.execute(
            statement,
            {
                "batch_size": batch_size,
                "lock_token": lock_token,
                "lock_duration_seconds": lock_duration_seconds,
                "outbox_id": outbox_id,
            },
        ).scalars().all()

        if not claimed_ids:
            return []

        messages_statement = (
            select(OutboxMessage)
            .where(
                OutboxMessage.outbox_id.in_(claimed_ids),
                OutboxMessage.lock_token == lock_token,
            )
            .order_by(OutboxMessage.outbox_id.asc())
        )

        return list(self.db.scalars(messages_statement).all())

    def mark_as_published(
        self,
        outbox_id: int,
        lock_token: UUID,
    ) -> bool:
        statement = (
            update(OutboxMessage)
            .where(
                OutboxMessage.outbox_id == outbox_id,
                OutboxMessage.status == "processing",
                OutboxMessage.lock_token == lock_token,
            )
            .values(
                status="published",
                published_at_utc=text("SYSUTCDATETIME()"),
                locked_until_utc=None,
                lock_token=None,
                last_error=None,
            )
        )

        result = self.db.execute(statement)
        return result.rowcount == 1

    def schedule_retry(
        self,
        outbox_id: int,
        lock_token: UUID,
        next_attempt_at_utc: datetime,
        error_message: str,
    ) -> bool:
        statement = (
            update(OutboxMessage)
            .where(
                OutboxMessage.outbox_id == outbox_id,
                OutboxMessage.status == "processing",
                OutboxMessage.lock_token == lock_token,
            )
            .values(
                status="pending",
                next_attempt_at_utc=next_attempt_at_utc,
                locked_until_utc=None,
                lock_token=None,
                last_error=error_message[:1000],
            )
        )

        result = self.db.execute(statement)
        return result.rowcount == 1

    def mark_as_failed(
        self,
        outbox_id: int,
        lock_token: UUID,
        error_message: str,
    ) -> bool:
        statement = (
            update(OutboxMessage)
            .where(
                OutboxMessage.outbox_id == outbox_id,
                OutboxMessage.status == "processing",
                OutboxMessage.lock_token == lock_token,
            )
            .values(
                status="failed",
                locked_until_utc=None,
                lock_token=None,
                last_error=error_message[:1000],
            )
        )

        result = self.db.execute(statement)
        return result.rowcount == 1

    def update(self, message: OutboxMessage) -> OutboxMessage:
        self.db.add(message)
        self.db.flush()
        return message
