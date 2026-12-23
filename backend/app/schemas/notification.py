from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class NotificationChannel(StrEnum):
    SLACK = "slack"
    EMAIL = "email"


class NotificationPriority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class NotificationMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str | None = Field(default=None, max_length=100)
    priority: NotificationPriority = NotificationPriority.NORMAL
    correlation_id: str | None = Field(default=None, max_length=100)


class NotificationDispatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    event_type: str = Field(
        min_length=2,
        max_length=100,
        pattern=r"^[A-Z][A-Z0-9_]+$"
    )
    channels: list[NotificationChannel] = Field(min_length=1)
    payload: dict[str, Any]
    metadata: NotificationMetadata | None = None

    @field_validator("channels")
    @classmethod
    def validate_unique_channels(cls, channels):
        if len(channels) != len(set(channels)):
            raise ValueError("Duplicate notification channels are not allowed")

        return channels


class NotificationDispatchResponse(BaseModel):
    notification_id: UUID
    event_id: UUID
    status: str
    channels: list[NotificationChannel]
    message: str