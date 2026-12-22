# 02. Component Architecture Diagram

## Purpose

This diagram describes the internal components of Notification Hub, their responsibilities, and their dependencies.

It highlights the separation between the API, application logic, domain abstractions, persistence, messaging infrastructure, and external provider integrations.

## Component Architecture

```mermaid
flowchart TB

    subgraph CLIENTS["Client Applications"]
        INTERNAL["Internal Services"]
        REACT["React Dashboard"]
    end

    subgraph API_LAYER["API Layer - FastAPI"]
        ROUTER["Notification Routes"]
        VALIDATION["Pydantic Validation"]
        AUTH["API Key Authentication"]
        MONITORING["Monitoring Routes"]
    end

    subgraph APPLICATION_LAYER["Application Layer"]
        DISPATCH["Dispatch Notification Use Case"]
        SERVICE["Notification Application Service"]
        ROUTING["Channel Processing Coordinator"]
    end

    subgraph DOMAIN_LAYER["Domain Layer"]
        ENTITY["Notification Entities"]
        INTERFACE["Notification Provider Interface"]
        REPOSITORY_INTERFACES["Repository Interfaces"]
        REGISTRY["Provider Registry"]
    end

    subgraph INFRASTRUCTURE["Infrastructure Layer"]
        
        subgraph DATABASE["Persistence"]
            NOTIFICATION_REPO["Notification Repository"]
            CHANNEL_REPO["Channel Repository"]
            ATTEMPT_REPO["Attempt Repository"]
            OUTBOX_REPO["Outbox Repository"]
            SQL[("SQL Server")]
        end

        subgraph MESSAGING["Messaging"]
            PUBLISHER["Outbox Publisher"]
            PRODUCER["Kafka Producer"]
            CONSUMER["Kafka Consumer"]
            WORKER["Notification Worker"]
            RETRY["Retry Scheduler"]
        end

        subgraph PROVIDERS["Provider Adapters"]
            SLACK["Slack Adapter"]
            EMAIL["Email Adapter"]
            FUTURE["Future Adapters"]
        end
    end

    INTERNAL --> ROUTER
    REACT --> MONITORING

    ROUTER --> AUTH
    AUTH --> VALIDATION
    VALIDATION --> DISPATCH

    MONITORING --> NOTIFICATION_REPO

    DISPATCH --> SERVICE
    SERVICE --> ROUTING

    ROUTING --> ENTITY
    SERVICE --> REPOSITORY_INTERFACES

    REPOSITORY_INTERFACES --> NOTIFICATION_REPO
    REPOSITORY_INTERFACES --> CHANNEL_REPO
    REPOSITORY_INTERFACES --> ATTEMPT_REPO
    REPOSITORY_INTERFACES --> OUTBOX_REPO

    NOTIFICATION_REPO --> SQL
    CHANNEL_REPO --> SQL
    ATTEMPT_REPO --> SQL
    OUTBOX_REPO --> SQL

    SQL --> PUBLISHER
    PUBLISHER --> OUTBOX_REPO
    PUBLISHER --> PRODUCER
    PRODUCER --> CONSUMER

    CONSUMER --> WORKER
    WORKER --> ROUTING
    WORKER --> REGISTRY
    REGISTRY --> INTERFACE

    INTERFACE -.-> SLACK
    INTERFACE -.-> EMAIL
    INTERFACE -.-> FUTURE

    WORKER --> CHANNEL_REPO
    WORKER --> ATTEMPT_REPO
    WORKER --> OUTBOX_REPO

    RETRY --> CHANNEL_REPO
    RETRY --> REGISTRY
```

## Component Responsibilities

| Component | Responsibility |
|---|---|
| Notification Routes | Receive dispatch requests. |
| Pydantic Validation | Validate incoming request structures. |
| Dispatch Use Case | Coordinate notification acceptance. |
| Application Service | Execute notification business logic. |
| Domain Entities | Represent notification business concepts. |
| Provider Registry | Resolve the correct provider implementation. |
| Repository Interfaces | Define persistence contracts. |
| Repository Implementations | Execute database operations. |
| Outbox Publisher | Publish pending events to Kafka. |
| Kafka Consumer | Receive notification events. |
| Notification Worker | Process notification channels. |
| Retry Scheduler | Execute due delivery retries. |
| Provider Adapters | Encapsulate external integrations. |

## Dependency Direction

The application layer depends on domain abstractions.

Infrastructure implementations provide the required technical details through dependency injection.

External provider SDKs remain isolated inside their respective adapters.

The frontend communicates through the API layer and never accesses infrastructure components directly.

**End of Component Architecture Diagram.**