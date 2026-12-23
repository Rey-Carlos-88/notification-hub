
from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Identity,
    Index,
    Integer,
    UniqueConstraint,
    func,
    text,
)

from sqlalchemy.dialects.mssql import (
    BIGINT,
    BINARY,
    DATETIME2,
    NVARCHAR,
    UNIQUEIDENTIFIER,
    VARCHAR,
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base


# ============================================================
# 1. NOTIFICATIONS
# ============================================================

class Notification(Base):

    __tablename__ = "Notifications"

    __table_args__ = (
        UniqueConstraint(
            "EventId",
            name="UQ_Notifications_EventId",
        ),

        CheckConstraint(
            "[Status] IN "
            "('accepted', 'processing', 'completed', "
            "'partially_failed', 'failed')",
            name="CK_Notifications_Status",
        ),

        CheckConstraint(
            "ISJSON([PayloadJson]) = 1",
            name="CK_Notifications_PayloadJson",
        ),

        CheckConstraint(
            "[MetadataJson] IS NULL OR ISJSON([MetadataJson]) = 1",
            name="CK_Notifications_MetadataJson",
        ),

        Index(
            "IX_Notifications_Status_CreatedAtUtc",
            "Status",
            "CreatedAtUtc",
        ),

        Index(
            "IX_Notifications_EventType_CreatedAtUtc",
            "EventType",
            "CreatedAtUtc",
        ),
    )

    notification_id: Mapped[UUID] = mapped_column(
        "NotificationId",
        UNIQUEIDENTIFIER(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    event_id: Mapped[UUID] = mapped_column(
        "EventId",
        UNIQUEIDENTIFIER(as_uuid=True),
        nullable=False,
    )

    event_type: Mapped[str] = mapped_column(
        "EventType",
        VARCHAR(100),
        nullable=False,
    )

    payload_json: Mapped[str] = mapped_column(
        "PayloadJson",
        NVARCHAR(None),
        nullable=False,
    )

    metadata_json: Mapped[str | None] = mapped_column(
        "MetadataJson",
        NVARCHAR(None),
        nullable=True,
    )

    request_hash: Mapped[bytes] = mapped_column(
        "RequestHash",
        BINARY(32),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        "Status",
        VARCHAR(30),
        nullable=False,
        default="accepted",
        server_default=text("'accepted'"),
    )

    correlation_id: Mapped[str | None] = mapped_column(
        "CorrelationId",
        VARCHAR(100),
        nullable=True,
    )

    created_at_utc: Mapped[object] = mapped_column(
        "CreatedAtUtc",
        DATETIME2(precision=3),
        nullable=False,
        server_default=func.sysutcdatetime(),
    )

    accepted_at_utc: Mapped[object] = mapped_column(
        "AcceptedAtUtc",
        DATETIME2(precision=3),
        nullable=False,
        server_default=func.sysutcdatetime(),
    )

    updated_at_utc: Mapped[object] = mapped_column(
        "UpdatedAtUtc",
        DATETIME2(precision=3),
        nullable=False,
        server_default=func.sysutcdatetime(),
        onupdate=func.sysutcdatetime(),
    )

    channels: Mapped[list[NotificationChannel]] = relationship(
        back_populates="notification",
    )

    outbox_messages: Mapped[list[OutboxMessage]] = relationship(
        back_populates="notification",
    )


# ============================================================
# 2. NOTIFICATION CHANNELS
# ============================================================

class NotificationChannel(Base):

    __tablename__ = "NotificationChannels"

    __table_args__ = (
        UniqueConstraint(
            "NotificationId",
            "ChannelName",
            name="UQ_NotificationChannels_Notification_Channel",
        ),

        CheckConstraint(
            "[Status] IN "
            "('pending', 'processing', 'sent', "
            "'retrying', 'dead_lettered')",
            name="CK_NotificationChannels_Status",
        ),

        CheckConstraint(
            "[MaxAttempts] > 0",
            name="CK_NotificationChannels_MaxAttempts",
        ),

        CheckConstraint(
            "[AttemptCount] >= 0",
            name="CK_NotificationChannels_AttemptCount",
        ),

        Index(
            "IX_NotificationChannels_Status_NextAttemptAtUtc",
            "Status",
            "NextAttemptAtUtc",
        ),
    )

    channel_id: Mapped[int] = mapped_column(
        "ChannelId",
        BIGINT,
        Identity(start=1, increment=1),
        primary_key=True,
    )

    notification_id: Mapped[UUID] = mapped_column(
        "NotificationId",
        UNIQUEIDENTIFIER(as_uuid=True),
        ForeignKey("Notifications.NotificationId"),
        nullable=False,
    )

    channel_name: Mapped[str] = mapped_column(
        "ChannelName",
        VARCHAR(50),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        "Status",
        VARCHAR(30),
        nullable=False,
        default="pending",
        server_default=text("'pending'"),
    )

    max_attempts: Mapped[int] = mapped_column(
        "MaxAttempts",
        Integer,
        nullable=False,
        default=4,
        server_default=text("4"),
    )

    attempt_count: Mapped[int] = mapped_column(
        "AttemptCount",
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    next_attempt_at_utc: Mapped[object | None] = mapped_column(
        "NextAttemptAtUtc",
        DATETIME2(precision=3),
        nullable=True,
    )

    last_error_code: Mapped[str | None] = mapped_column(
        "LastErrorCode",
        VARCHAR(100),
        nullable=True,
    )

    last_error_message: Mapped[str | None] = mapped_column(
        "LastErrorMessage",
        NVARCHAR(1000),
        nullable=True,
    )

    created_at_utc: Mapped[object] = mapped_column(
        "CreatedAtUtc",
        DATETIME2(precision=3),
        nullable=False,
        server_default=func.sysutcdatetime(),
    )

    updated_at_utc: Mapped[object] = mapped_column(
        "UpdatedAtUtc",
        DATETIME2(precision=3),
        nullable=False,
        server_default=func.sysutcdatetime(),
        onupdate=func.sysutcdatetime(),
    )

    notification: Mapped[Notification] = relationship(
        back_populates="channels",
    )

    attempts: Mapped[list[NotificationAttempt]] = relationship(
        back_populates="channel",
    )


# ============================================================
# 3. NOTIFICATION ATTEMPTS
# ============================================================

class NotificationAttempt(Base):

    __tablename__ = "NotificationAttempts"

    __table_args__ = (
        UniqueConstraint(
            "ChannelId",
            "AttemptNumber",
            name="UQ_NotificationAttempts_Channel_Attempt",
        ),

        CheckConstraint(
            "[AttemptNumber] > 0",
            name="CK_NotificationAttempts_AttemptNumber",
        ),

        CheckConstraint(
            "[Status] IN "
            "('in_progress', 'succeeded', "
            "'retry_scheduled', 'failed')",
            name="CK_NotificationAttempts_Status",
        ),

        Index(
            "IX_NotificationAttempts_Channel_StartedAtUtc",
            "ChannelId",
            "StartedAtUtc",
        ),
    )

    attempt_id: Mapped[int] = mapped_column(
        "AttemptId",
        BIGINT,
        Identity(start=1, increment=1),
        primary_key=True,
    )

    channel_id: Mapped[int] = mapped_column(
        "ChannelId",
        BIGINT,
        ForeignKey("NotificationChannels.ChannelId"),
        nullable=False,
    )

    attempt_number: Mapped[int] = mapped_column(
        "AttemptNumber",
        Integer,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        "Status",
        VARCHAR(30),
        nullable=False,
        default="in_progress",
        server_default=text("'in_progress'"),
    )

    provider_name: Mapped[str | None] = mapped_column(
        "ProviderName",
        VARCHAR(100),
        nullable=True,
    )

    provider_message_id: Mapped[str | None] = mapped_column(
        "ProviderMessageId",
        VARCHAR(255),
        nullable=True,
    )

    error_code: Mapped[str | None] = mapped_column(
        "ErrorCode",
        VARCHAR(100),
        nullable=True,
    )

    error_message: Mapped[str | None] = mapped_column(
        "ErrorMessage",
        NVARCHAR(1000),
        nullable=True,
    )

    started_at_utc: Mapped[object] = mapped_column(
        "StartedAtUtc",
        DATETIME2(precision=3),
        nullable=False,
        server_default=func.sysutcdatetime(),
    )

    completed_at_utc: Mapped[object | None] = mapped_column(
        "CompletedAtUtc",
        DATETIME2(precision=3),
        nullable=True,
    )

    channel: Mapped[NotificationChannel] = relationship(
        back_populates="attempts",
    )


# ============================================================
# 4. OUTBOX MESSAGES
# ============================================================

class OutboxMessage(Base):

    __tablename__ = "OutboxMessages"

    __table_args__ = (
        UniqueConstraint(
            "MessageId",
            name="UQ_OutboxMessages_MessageId",
        ),

        CheckConstraint(
            "[Status] IN ('pending', 'processing', 'published', 'failed')",
            name="CK_OutboxMessages_Status",
        ),

        CheckConstraint(
            "[AttemptCount] >= 0",
            name="CK_OutboxMessages_AttemptCount",
        ),

        CheckConstraint(
            "ISJSON([EventPayloadJson]) = 1",
            name="CK_OutboxMessages_EventPayloadJson",
        ),

        Index(
            "IX_OutboxMessages_Status_NextAttemptAtUtc",
            "Status",
            "NextAttemptAtUtc",
            "OutboxId",
        ),

        Index(
            "IX_OutboxMessages_NotificationId_CreatedAtUtc",
            "NotificationId",
            "CreatedAtUtc",
        ),
    )

    outbox_id: Mapped[int] = mapped_column(
        "OutboxId",
        BIGINT,
        Identity(start=1, increment=1),
        primary_key=True,
    )

    notification_id: Mapped[UUID] = mapped_column(
        "NotificationId",
        UNIQUEIDENTIFIER(as_uuid=True),
        ForeignKey("Notifications.NotificationId"),
        nullable=False,
    )

    message_id: Mapped[UUID] = mapped_column(
        "MessageId",
        UNIQUEIDENTIFIER(as_uuid=True),
        nullable=False,
        default=uuid4,
    )

    message_type: Mapped[str] = mapped_column(
        "MessageType",
        VARCHAR(100),
        nullable=False,
    )

    destination_topic: Mapped[str] = mapped_column(
        "DestinationTopic",
        VARCHAR(255),
        nullable=False,
    )

    message_key: Mapped[str] = mapped_column(
        "MessageKey",
        VARCHAR(255),
        nullable=False,
    )

    event_payload_json: Mapped[str] = mapped_column(
        "EventPayloadJson",
        NVARCHAR(None),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        "Status",
        VARCHAR(20),
        nullable=False,
        default="pending",
        server_default=text("'pending'"),
    )

    attempt_count: Mapped[int] = mapped_column(
        "AttemptCount",
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    created_at_utc: Mapped[object] = mapped_column(
        "CreatedAtUtc",
        DATETIME2(precision=3),
        nullable=False,
        server_default=func.sysutcdatetime(),
    )

    published_at_utc: Mapped[object | None] = mapped_column(
        "PublishedAtUtc",
        DATETIME2(precision=3),
        nullable=True,
    )

    next_attempt_at_utc: Mapped[object | None] = mapped_column(
        "NextAttemptAtUtc",
        DATETIME2(precision=3),
        nullable=True,
    )

    locked_until_utc: Mapped[object | None] = mapped_column(
        "LockedUntilUtc",
        DATETIME2(precision=3),
        nullable=True,
    )

    lock_token: Mapped[UUID | None] = mapped_column(
        "LockToken",
        UNIQUEIDENTIFIER(as_uuid=True),
        nullable=True,
    )

    last_error: Mapped[str | None] = mapped_column(
        "LastError",
        NVARCHAR(1000),
        nullable=True,
    )

    notification: Mapped[Notification] = relationship(
        back_populates="outbox_messages",
    )
