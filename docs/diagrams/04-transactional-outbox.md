# 04. Transactional Outbox Diagram

## Purpose

This diagram illustrates how the Transactional Outbox pattern coordinates SQL Server persistence and Kafka event publication.

It also demonstrates how the same mechanism supports terminal channel failure events sent to the Dead Letter Queue.

## Transactional Outbox Flow

```mermaid
flowchart TD

    START["Notification Request Accepted by API"]

    subgraph TRANSACTION["SQL Server Transaction"]
        BEGIN["BEGIN TRANSACTION"]

        NOTIFICATION["Insert Notification"]
        CHANNELS["Insert Notification Channels"]
        OUTBOX["Insert notification.requested Outbox Event"]

        COMMIT{"Commit Successful?"}

        ROLLBACK["ROLLBACK TRANSACTION"]
    end

    RESPONSE["Return HTTP 202 Accepted"]

    subgraph PUBLISHER["Outbox Publisher"]
        CLAIM["Claim Pending Outbox Records"]

        LEASE["Assign Time-Limited Lease"]

        ROUTE{"Select Destination Topic"}

        MAIN["notification.events"]

        DLQ["notification.events.dlq"]

        PUBLISHED["Mark Outbox Record as Published"]

        FAILED["Publication Failed"]

        RETRY["Increment Attempt Count<br/>Set NextAttemptAtUtc"]

        RELEASE["Release or Expire Lease"]
    end

    KAFKA[["Apache Kafka"]]

    START --> BEGIN

    BEGIN --> NOTIFICATION

    NOTIFICATION --> CHANNELS

    CHANNELS --> OUTBOX

    OUTBOX --> COMMIT

    COMMIT -->|Yes| RESPONSE

    COMMIT -->|No| ROLLBACK

    ROLLBACK --> END_ERROR["Return Acceptance Error"]

    COMMIT -->|Yes| CLAIM

    CLAIM --> LEASE

    LEASE --> ROUTE

    ROUTE -->|Notification Event| MAIN

    ROUTE -->|Dead Letter Event| DLQ

    MAIN --> KAFKA

    DLQ --> KAFKA

    KAFKA -->|Broker Acknowledgment| PUBLISHED

    KAFKA -->|Publication Error| FAILED

    FAILED --> RETRY

    RETRY --> RELEASE

    RELEASE --> CLAIM

    PUBLISHED --> END["Outbox Event Published"]
```

## Outbox Processing Responsibilities

### 1. Atomic Persistence

The notification, requested channel records, and original Outbox event are inserted within the same database transaction.

Either every operation succeeds or the transaction is rolled back.

### 2. Event Claiming

The Outbox Publisher claims pending records using an atomic database operation and a time-limited lease.

This prevents concurrent publisher instances from claiming the same record during normal operation.

### 3. Kafka Publication

The publisher reads the destination topic from the Outbox message.

The main notification event is published to:

`notification.events`

Terminal channel failure events are published to:

`notification.events.dlq`

### 4. Publication Acknowledgment

After Kafka confirms publication, the Outbox record is marked as published.

### 5. Publication Failure

If Kafka publication fails, the Outbox record remains available for another attempt.

A bounded exponential backoff policy will control transient publication retries.

### 6. Duplicate Publication

A publisher failure after Kafka acknowledgment but before the database update may result in duplicate event publication.

The receiving consumer must therefore validate event identifiers and implement idempotent processing.

## DLQ Event Creation

When a channel reaches a terminal failure, its status and corresponding DLQ Outbox event are persisted in the same SQL Server transaction.

This ensures that the application does not depend on an uncoordinated direct database write and Kafka publication.

**End of Transactional Outbox Diagram.**