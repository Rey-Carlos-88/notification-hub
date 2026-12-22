# 01. System Context Diagram

## Purpose

This diagram represents the high-level interaction between Notification Hub, internal applications, external notification providers, infrastructure components, and dashboard users.

It identifies the system boundaries and the primary communication flows.

## System Context

```mermaid
flowchart LR

    subgraph ACTORS["External Systems and Actors"]
        CLIENT["Internal Services"]
        ADMIN["Operations Administrator"]
    end

    subgraph HUB["Notification Hub"]

        API["Notification API<br/>FastAPI"]

        DB[("SQL Server")]

        OUTBOX["Outbox Publisher"]

        KAFKA[["Apache Kafka"]]

        WORKER["Notification Worker<br/>+ Retry Scheduler"]

        FRONTEND["React Dashboard"]
    end

    subgraph PROVIDERS["External Notification Providers"]
        SLACK["Slack"]
        EMAIL["Email Provider"]
        FUTURE["Future Providers<br/>Telegram / WhatsApp / SMS"]
    end

    CLIENT -->|"POST /v1/notifications/dispatch"| API

    API -->|"Persist notification,<br/>channels and Outbox"| DB

    DB -->|"Pending Outbox records"| OUTBOX

    OUTBOX -->|"Publish to configured topic"| KAFKA

    KAFKA -->|"Notification events"| WORKER

    WORKER -->|"Provider Adapter"| SLACK
    WORKER -->|"Provider Adapter"| EMAIL
    WORKER -->|"Provider Adapter"| FUTURE

    WORKER -->|"Persist attempts,<br/>statuses and DLQ Outbox events"| DB

    ADMIN -->|"Access dashboard"| FRONTEND

    FRONTEND -->|"Read-only HTTP requests"| API
```

## Main Interactions

| Source | Destination | Purpose |
|---|---|---|
| Internal Services | Notification API | Submit notification requests. |
| Notification API | SQL Server | Persist requests and Outbox events. |
| SQL Server | Outbox Publisher | Provide pending events. |
| Outbox Publisher | Kafka | Publish notification events. |
| Kafka | Notification Worker | Distribute events for processing. |
| Notification Worker | External Providers | Deliver notifications. |
| Notification Worker | SQL Server | Persist delivery outcomes. |
| React Dashboard | Notification API | Retrieve monitoring information. |

## Architectural Boundaries

Internal services interact with the system through a single notification dispatch endpoint.

External notification providers are isolated behind provider adapters.

SQL Server and Kafka remain internal infrastructure dependencies.

The React dashboard does not communicate directly with the database or messaging infrastructure.

**End of System Context Diagram.**