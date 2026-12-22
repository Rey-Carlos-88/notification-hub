# 05. Deployment Architecture Diagram

## Purpose

This diagram describes the deployment structure of Notification Hub within the local Docker Compose environment.

It identifies application containers, infrastructure dependencies, external integrations, and communication paths.

## Docker Compose Deployment

```mermaid
flowchart TB

    subgraph EXTERNAL["External Environment"]
        CLIENT["Internal Services"]

        BROWSER["Administrator Browser"]

        PROVIDERS["External Providers<br/>Slack / Email / Future Channels"]
    end

    subgraph DOCKER["Docker Compose Environment"]

        subgraph FRONTEND_LAYER["Frontend Services"]
            FRONTEND["frontend<br/>React + TypeScript<br/>Development Port: 5173"]
        end

        subgraph BACKEND_LAYER["Backend Services"]
            API["backend-api<br/>FastAPI<br/>Port: 8000"]

            OUTBOX["outbox-publisher<br/>Python Background Process"]

            WORKER["notification-worker<br/>Kafka Consumer<br/>Retry Scheduler"]
        end

        subgraph INFRA_LAYER["Infrastructure Services"]
            KAFKA[["kafka<br/>Apache Kafka"]]

            SQL[("sqlserver<br/>Microsoft SQL Server")]
        end

        subgraph NETWORK["Internal Docker Network"]
            NETWORK_LABEL["Application and Infrastructure Communication"]
        end

        FRONTEND --> API

        API --> SQL

        OUTBOX --> SQL

        OUTBOX --> KAFKA

        KAFKA --> WORKER

        WORKER --> SQL

        NETWORK_LABEL --- API
        NETWORK_LABEL --- KAFKA
        NETWORK_LABEL --- SQL
    end

    CLIENT -->|"HTTP POST :8000"| API

    BROWSER -->|"HTTP :5173"| FRONTEND

    WORKER -->|"HTTPS"| PROVIDERS
```

## Container Responsibilities

| Container | Responsibility | Main Dependency |
|---|---|---|
| frontend | Serve the React monitoring dashboard. | backend-api |
| backend-api | Expose notification and monitoring endpoints. | sqlserver |
| outbox-publisher | Publish pending Outbox events. | sqlserver, kafka |
| notification-worker | Consume events and process notification delivery. | kafka, sqlserver, providers |
| kafka | Distribute notification events. | Docker network |
| sqlserver | Persist notification data. | Persistent volume |

## Network Architecture

The containers will communicate using an internal Docker network.

The main communication paths are:

- Internal services to backend-api.
- frontend to backend-api.
- backend-api to sqlserver.
- outbox-publisher to sqlserver and kafka.
- notification-worker to kafka and sqlserver.
- notification-worker to external notification providers.

The React application does not connect directly to Kafka or SQL Server.

## Port Configuration

The following ports represent the proposed local development configuration.

| Service | Port | Exposure |
|---|---:|---|
| FastAPI | 8000 | Host and Docker network. |
| React development server | 5173 | Host and Docker network. |
| SQL Server | 1433 | Local development access and Docker network. |
| Kafka | 9092 | Docker network, with host access only when required. |

Actual port mappings will be defined and verified in docker-compose.yml.

## Persistence

SQL Server will use a persistent Docker volume to retain database information across container restarts.

Kafka persistence will also be configured according to the selected local broker setup.

## Environment Variables

The containers will use environment-specific variables for:

- Database connection strings.
- Kafka bootstrap servers.
- API authentication keys.
- Provider credentials.
- Application configuration.

Secrets must remain outside the source code repository.

## Deployment Scope

The proposed deployment is intended for:

- Local development.
- Functional testing.
- Technical demonstration.
- Proof of Concept validation.

Docker Compose will not be presented as a production high-availability orchestration solution.

**End of Deployment Architecture Diagram.**