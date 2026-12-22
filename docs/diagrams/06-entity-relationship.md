# 06. Entity Relationship Diagram

## Purpose

This diagram represents the relational database model used by Notification Hub.

It illustrates the four main database entities, their primary keys, foreign keys, unique identifiers, and relationships.

## Database Entities

The initial data model contains:

- Notifications.
- NotificationChannels.
- NotificationAttempts.
- OutboxMessages.

## Entity Relationship Diagram

```mermaid
erDiagram

    Notifications ||--o{ NotificationChannels : contains

    NotificationChannels ||--o{ NotificationAttempts : records

    Notifications ||--o{ OutboxMessages : generates

    Notifications {
        uniqueidentifier NotificationId PK
        uniqueidentifier EventId UK
        varchar EventType
        nvarchar PayloadJson
        nvarchar MetadataJson
        binary RequestHash
        varchar Status
        varchar CorrelationId
        datetime2 CreatedAtUtc
        datetime2 AcceptedAtUtc
        datetime2 UpdatedAtUtc
    }

    NotificationChannels {
        bigint ChannelId PK
        uniqueidentifier NotificationId FK
        varchar ChannelName
        varchar Status
        int MaxAttempts
        int AttemptCount
        datetime2 NextAttemptAtUtc
        varchar LastErrorCode
        nvarchar LastErrorMessage
        datetime2 CreatedAtUtc
        datetime2 UpdatedAtUtc
    }

    NotificationAttempts {
        bigint AttemptId PK
        bigint ChannelId FK
        int AttemptNumber
        varchar Status
        varchar ProviderName
        varchar ProviderMessageId
        varchar ErrorCode
        nvarchar ErrorMessage
        datetime2 StartedAtUtc
        datetime2 CompletedAtUtc
    }

    OutboxMessages {
        bigint OutboxId PK
        uniqueidentifier NotificationId FK
        uniqueidentifier MessageId UK
        varchar MessageType
        varchar DestinationTopic
        varchar MessageKey
        nvarchar EventPayloadJson
        varchar Status
        int AttemptCount
        datetime2 CreatedAtUtc
        datetime2 PublishedAtUtc
        datetime2 NextAttemptAtUtc
        datetime2 LockedUntilUtc
        uniqueidentifier LockToken
        nvarchar LastError
    }
```

---

# 1. Entity Relationships

## 1.1 Notifications to NotificationChannels

Relationship: One-to-Many.

A single notification may request multiple communication channels.

Each channel record belongs to exactly one notification.

The database enforces this relationship through:

`NotificationChannels.NotificationId`

Foreign key:

`Notifications.NotificationId`

Unique constraint:

`UNIQUE (NotificationId, ChannelName)`

## 1.2 NotificationChannels to NotificationAttempts

Relationship: One-to-Many.

Each channel may have multiple delivery attempts.

Every attempt belongs to one channel.

The database enforces this relationship through:

`NotificationAttempts.ChannelId`

Foreign key:

`NotificationChannels.ChannelId`

Unique constraint:

`UNIQUE (ChannelId, AttemptNumber)`

## 1.3 Notifications to OutboxMessages

Relationship: One-to-Many.

A notification may generate multiple events during its lifecycle.

Initial event:

`notification.requested`

Terminal channel failure event:

`notification.channel.dead_lettered`

The relationship is enforced through:

`OutboxMessages.NotificationId`

Foreign key:

`Notifications.NotificationId`

Outbox message identifier:

`UNIQUE (MessageId)`

NotificationId is not unique in OutboxMessages because multiple event messages may belong to the same notification.

---

# 2. Primary Keys and Foreign Keys

| Table | Primary Key | Foreign Keys |
|---|---|---|
| Notifications | NotificationId | None |
| NotificationChannels | ChannelId | NotificationId |
| NotificationAttempts | AttemptId | ChannelId |
| OutboxMessages | OutboxId | NotificationId |

All foreign key relationships must preserve referential integrity.

---

# 3. Unique Constraints

| Table | Unique Constraint | Purpose |
|---|---|---|
| Notifications | EventId | Request-level idempotency. |
| NotificationChannels | NotificationId + ChannelName | Prevent duplicate channel records. |
| NotificationAttempts | ChannelId + AttemptNumber | Prevent duplicate delivery attempts. |
| OutboxMessages | MessageId | Ensure unique event identifiers. |

---

# 4. Data Consistency

The database will enforce the notification acceptance transaction.

The following records must be persisted atomically:

- Notification.
- Requested channels.
- Original notification Outbox event.

For terminal delivery failures, the channel status and the corresponding DLQ Outbox record will also be persisted within the same SQL Server transaction.

Event publication will occur asynchronously through the Outbox Publisher.

---

# 5. Idempotency Relationships

The EventId field in Notifications identifies external requests.

The RequestHash field allows the application to compare the content of repeated requests.

The NotificationId associates the original request with all subsequent channel processing and event publication records.

Channel-level unique constraints prevent the same requested destination from being registered multiple times.

The combination of these identifiers supports duplicate detection across the notification lifecycle.

---

# 6. Data Model Summary

The relational model separates notification acceptance, delivery execution, attempt history, and event publication.

The one-to-many relationships between Notifications and OutboxMessages allow the system to publish different event types throughout the notification lifecycle without changing the database structure.

This model supports the extensibility and traceability requirements of Notification Hub while preserving transactional consistency.

**End of Entity Relationship Diagram.**