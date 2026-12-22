# 03. Notification Processing Sequence Diagram

## Purpose

This diagram describes the complete notification lifecycle.

It separates synchronous request acceptance from asynchronous event publication and channel delivery.

## End-to-End Notification Sequence

```mermaid
sequenceDiagram

    autonumber

    participant Client as Internal Service
    participant API as FastAPI
    participant App as Application Service
    participant DB as SQL Server
    participant Publisher as Outbox Publisher
    participant Kafka as Apache Kafka
    participant Worker as Notification Worker
    participant Registry as Provider Registry
    participant Provider as External Provider

    Client->>API: POST /v1/notifications/dispatch

    API->>API: Authenticate and validate request

    API->>App: Dispatch notification

    App->>App: Calculate request hash

    App->>DB: Begin SQL transaction

    App->>DB: Insert notification

    App->>DB: Insert requested channels

    App->>DB: Insert notification.requested Outbox event

    DB-->>App: Transaction committed

    App-->>API: Notification accepted

    API-->>Client: HTTP 202 Accepted

    Note over Publisher,DB: Asynchronous event publication

    Publisher->>DB: Claim pending Outbox records

    DB-->>Publisher: Claimed Outbox messages

    Publisher->>Kafka: Publish notification event

    Kafka-->>Publisher: Broker acknowledgment

    Publisher->>DB: Mark Outbox message as published

    Note over Kafka,Worker: Asynchronous notification processing

    Kafka->>Worker: Consume notification event

    loop For each requested channel

        Worker->>DB: Check channel processing status

        Worker->>Registry: Resolve provider

        Registry-->>Worker: Provider implementation

        Worker->>DB: Create delivery attempt

        Worker->>Provider: Send notification

        alt Provider accepts delivery

            Provider-->>Worker: Successful response

            Worker->>DB: Mark attempt succeeded

            Worker->>DB: Mark channel sent

        else Transient provider failure

            Provider-->>Worker: Temporary failure

            Worker->>DB: Mark attempt retry_scheduled

            Worker->>DB: Schedule next attempt

            Note over Worker,DB: Retry Scheduler will process the channel later

        else Permanent failure or retry exhaustion

            Provider-->>Worker: Terminal failure

            Worker->>DB: Begin SQL transaction

            Worker->>DB: Mark channel dead_lettered

            Worker->>DB: Insert DLQ Outbox event

            Worker->>DB: Commit transaction

        end

    end

    Worker->>Kafka: Commit consumed offset

    Note over Publisher,Kafka: Outbox Publisher handles DLQ events

    Publisher->>DB: Retrieve pending DLQ event

    Publisher->>Kafka: Publish to notification.events.dlq

    Kafka-->>Publisher: Broker acknowledgment

    Publisher->>DB: Mark DLQ Outbox event as published
```

## Processing Guarantees

The API response represents durable request acceptance, not final delivery.

Each requested channel is processed independently.

The Notification Worker records a durable outcome for every requested channel before committing the original Kafka consumer offset.

Transient errors are scheduled for retry.

Terminal failures generate persistent DLQ Outbox messages.

The design uses at-least-once event processing with idempotent handling.

**End of Notification Processing Sequence.**