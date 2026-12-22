# Notification Hub
# System Architecture Document

| Property | Description |
|---|---|
| Project | Notification Hub |
| Document | System Architecture |
| Version | 1.1 |
| Status | Proposed |
| Architecture Style | Event-Driven Architecture |
| Application Architecture | Layered Architecture with Clean Architecture principles |
| Backend | Python + FastAPI |
| Messaging | Apache Kafka |
| Frontend | React + TypeScript |
| Database | Microsoft SQL Server |
| ORM | SQLAlchemy |
| Infrastructure | Docker Compose |

---

# 1. Architecture Overview

## 1.1 Introduction

Notification Hub is a centralized notification microservice designed to receive business events from internal applications and distribute notifications through multiple communication channels.

The solution follows an Event-Driven Architecture (EDA), separating notification acceptance from notification delivery.

Internal applications interact with a single dispatch endpoint and do not require direct integrations with external messaging providers.

The platform uses Apache Kafka for asynchronous event distribution, Microsoft SQL Server for transactional persistence, and Python with FastAPI for backend services.

A React application provides operational visibility into notification activity and delivery statuses.

## 1.2 Architectural Goals

The architecture is designed to achieve:

- Loose coupling between internal applications and external communication providers.
- Separation of business logic and infrastructure.
- Asynchronous notification delivery.
- Independent channel processing.
- Extensibility through provider abstractions.
- Reliable event publication through Transactional Outbox.
- Idempotent request and message processing.
- Centralized notification persistence and traceability.
- Independent scaling of API and background workers.
- Maintainability and testability.

## 1.3 Architecture Principles

The implementation will follow:

- Single Responsibility Principle.
- Open/Closed Principle.
- Dependency Inversion Principle.
- Separation of Concerns.
- High Cohesion and Loose Coupling.
- Interface-based provider integration.
- Dependency Injection.
- Asynchronous Event Processing.

## 1.4 High-Level System Context

The system interacts with the following external actors and components:

| Actor / Component | Responsibility |
|---|---|
| Internal Services | Submit notification requests. |
| Notification Hub API | Receive and validate requests. |
| SQL Server | Persist notifications, delivery records, attempts, and Outbox events. |
| Apache Kafka | Distribute notification events. |
| Notification Providers | Deliver notifications through external channels. |
| React Dashboard | Display operational information. |
| Administrators | Monitor notification activity and failures. |

See the [System Context Diagram](diagrams/01-system-context.md).

---

# 2. Component Architecture

## 2.1 Main Components

The solution is divided into logical components with independent responsibilities.

| Component | Responsibility | Technology |
|---|---|---|
| Notification API | Receive and validate requests. | FastAPI |
| Application Layer | Execute notification use cases and business rules. | Python |
| Domain Layer | Define business entities and abstractions. | Python |
| Persistence Layer | Manage database operations. | SQLAlchemy / SQL Server |
| Outbox Publisher | Publish pending events to Kafka. | Python |
| Messaging Infrastructure | Distribute events between producers and consumers. | Apache Kafka |
| Notification Worker | Consume events and execute notification processing. | Python |
| Retry Scheduler | Process channels with scheduled retries. | Python |
| Provider Registry | Resolve registered notification implementations. | Python |
| Provider Adapters | Encapsulate external integrations. | Python |
| Monitoring API | Expose notification history and statuses. | FastAPI |
| Dashboard | Visualize notification information. | React / TypeScript |

The Monitoring API is part of the Notification API deployment. It does not introduce another notification dispatch entry point.

See the [Component Diagram](diagrams/02-component-diagram.md).

## 2.2 Notification API

The Notification API exposes the unique HTTP entry point for creating notification requests.

Primary endpoint:

`POST /v1/notifications/dispatch`

Responsibilities:

- Authenticate internal service requests.
- Validate incoming JSON payloads.
- Validate event types and requested channels.
- Apply idempotency rules.
- Invoke the dispatch use case.
- Persist notification information.
- Return standardized HTTP responses.

The API must not execute external notification delivery directly.

## 2.3 Application Layer

The Application Layer contains the notification use cases and coordinates the domain and persistence operations.

Main responsibilities:

- Process notification dispatch commands.
- Enforce business validation rules.
- Coordinate request idempotency.
- Persist notification and channel records.
- Create Outbox messages.
- Coordinate notification status transitions.

It must not depend directly on Kafka clients, provider SDKs, or SQLAlchemy implementations.

## 2.4 Domain Layer

The Domain Layer contains business entities, value objects, status definitions, and interfaces required by the application.

Examples:

- Notification.
- NotificationChannel.
- NotificationAttempt.
- NotificationProvider.
- NotificationRepository.
- OutboxRepository.

The domain layer remains independent of infrastructure-specific implementations.

## 2.5 Persistence Layer

The persistence layer manages SQL Server access through repository implementations.

Responsibilities:

- Store notification requests.
- Store channel processing states.
- Record delivery attempts.
- Manage Outbox messages.
- Execute transactional operations.
- Retrieve information for monitoring.

SQLAlchemy will provide database mapping and transaction management.

## 2.6 Outbox Publisher

The Outbox Publisher is an independent background process.

It retrieves pending Outbox records from SQL Server and publishes them to their configured Kafka destination topics.

Responsibilities:

- Claim pending Outbox records.
- Coordinate concurrent publishers using time-limited leases.
- Publish messages to Kafka.
- Handle publication failures.
- Update publication status.
- Retry transient publication failures.

The publisher will support different event destinations, including:

- `notification.events`
- `notification.events.dlq`

Kafka availability is not required for the API to accept a request when SQL Server is available and the notification and Outbox records are successfully committed.

## 2.7 Notification Worker

The Notification Worker consumes events from Kafka and executes channel-specific delivery operations.

Responsibilities:

- Consume notification events.
- Validate event envelopes.
- Apply idempotent processing.
- Resolve notification providers.
- Execute channel strategies.
- Persist delivery results.
- Schedule transient failures.
- Route terminal failures to the DLQ through Outbox messages.

The worker will process channels independently.

## 2.8 Retry Scheduler

The Retry Scheduler operates as a background task within the Notification Worker deployment for the initial Proof of Concept.

It queries SQL Server for channel records whose `NextAttemptAtUtc` is due.

It claims eligible delivery records and executes the corresponding provider adapter.

This approach allows scheduled retries without requiring Kafka delayed-message functionality for the initial implementation.

## 2.9 Provider Registry and Adapters

The Provider Registry resolves the appropriate notification implementation according to the requested channel.

Initial implementations:

- Slack Adapter.
- Email Adapter.

Future integrations:

- Telegram.
- WhatsApp.
- SMS.
- Push Notifications.

Each adapter implements a common notification provider contract.

The core application does not depend on provider-specific SDKs or HTTP payload formats.

## 2.10 React Dashboard

The React dashboard provides operational visibility.

Capabilities:

- Notification statistics.
- Notification history.
- Channel filtering.
- Status filtering.
- Individual notification details.
- Delivery attempt history.
- Processing failures.

The dashboard communicates exclusively with the backend API.

It does not connect directly to Kafka or SQL Server.

---

# 3. Notification Processing Architecture

## 3.1 Request Acceptance Flow

The notification acceptance lifecycle follows these steps:

1. An internal service submits a notification request.
2. FastAPI authenticates and validates the request.
3. The application layer applies business rules and calculates the request hash.
4. SQL Server begins a transaction.
5. The notification record is inserted.
6. Requested channel records are inserted.
7. The corresponding Outbox event is inserted.
8. SQL Server commits the transaction.
9. FastAPI returns HTTP 202 Accepted.

The response indicates that the request has been durably accepted for asynchronous processing.

It does not indicate successful Kafka publication or provider delivery.

If SQL Server is unavailable or the acceptance transaction cannot be committed, the API must not return HTTP 202.

## 3.2 Asynchronous Delivery Flow

After acceptance:

1. The Outbox Publisher claims pending events.
2. The event is published to `notification.events`.
3. Kafka acknowledges the publication.
4. The Outbox record is marked as published.
5. The Notification Worker consumes the event.
6. The worker identifies the requested channels.
7. The Provider Registry resolves the corresponding adapters.
8. Each channel executes independently.
9. Delivery attempts and statuses are persisted in SQL Server.
10. Transient failures are scheduled for retry.
11. Terminal delivery failures generate DLQ Outbox messages.
12. The Outbox Publisher publishes those messages to `notification.events.dlq`.

See the [Notification Processing Sequence](diagrams/03-notification-sequence.md).

## 3.3 Channel Independence

Every requested communication channel has an independent delivery lifecycle.

Example:

| Channel | Status | Attempts |
|---|---|---:|
| Slack | sent | 1 |
| Email | retrying | 3 |

A successfully delivered Slack notification must not be sent again because Email requires another attempt.

Channel status is the authoritative source for determining whether another delivery attempt is required.

## 3.4 Notification Status Aggregation

The overall notification status is derived from its individual channel states.

| Condition | Notification Status |
|---|---|
| Request accepted and not yet processed | accepted |
| At least one channel is still active | processing |
| All channels are sent | completed |
| All channels are terminal and some were sent | partially_failed |
| All channels are terminal and none were sent | failed |

Terminal channel states are:

- sent
- dead_lettered

The aggregate status must be recalculated whenever a channel reaches a new durable state.

---

# 4. Transactional Outbox Architecture

## 4.1 Problem Statement

SQL Server and Kafka are independent infrastructure systems.

A failure between committing a notification record and publishing its corresponding Kafka event could cause inconsistent processing states.

For example:

- SQL Server successfully commits the notification.
- Kafka becomes temporarily unavailable.
- Event publication fails.

Without an additional consistency mechanism, the accepted notification could remain stored without being distributed.

## 4.2 Proposed Solution

Implement the Transactional Outbox pattern.

The notification record, channel records, and original Outbox event are committed within the same SQL Server transaction.

A separate publisher process retrieves pending records and sends them to Kafka.

The same Outbox mechanism will be used to publish channel-level DLQ events, providing a consistent event publication strategy.

## 4.3 Outbox Event Types

| Event Type | Destination Topic | Purpose |
|---|---|---|
| notification.requested | notification.events | Start notification processing. |
| notification.channel.dead_lettered | notification.events.dlq | Record a terminal channel delivery failure. |

An Outbox record will include its destination topic, message identifier, event type, and serialized payload.

## 4.4 Publisher Coordination

The Outbox Publisher will claim records through a time-limited lease.

The lease will prevent concurrent publisher processes from simultaneously claiming the same pending record during normal operation.

If the publisher crashes, another process may claim the record after the lease expires.

## 4.5 Failure Handling

If Kafka publication fails:

- The Outbox record remains available.
- AttemptCount is incremented.
- NextAttemptAtUtc is calculated.
- The publication lease is released or allowed to expire.
- The publisher retries according to the configured backoff policy.

If Kafka acknowledges publication but SQL Server fails before the record can be marked as published, the message may be published again.

Consumers must therefore be idempotent.

See the [Transactional Outbox Diagram](diagrams/04-transactional-outbox.md).

---

# 5. Event-Driven Messaging Architecture

## 5.1 Kafka Topics

The initial implementation will define:

| Topic | Responsibility |
|---|---|
| notification.events | Accepted notification events. |
| notification.events.dlq | Terminal channel failure events. |

## 5.2 Event Producer

The Outbox Publisher is responsible for publishing all persisted Outbox messages.

It will use the message destination stored in each Outbox record.

The Kafka message key will be the NotificationId.

This supports partition affinity for events belonging to the same notification, although ordering is only guaranteed within a Kafka partition.

## 5.3 Event Consumer

The Notification Worker consumes from `notification.events`.

Processing requirements:

- Validate the event schema version.
- Identify notification records.
- Verify channel processing states.
- Execute pending delivery operations.
- Persist each delivery outcome.
- Persist retry schedules.
- Persist DLQ publication requests when required.
- Commit the Kafka offset only after durable processing outcomes have been recorded for every requested channel.

## 5.4 Retry Processing

Transient provider failures are not immediately treated as final notification failures.

The worker records the attempt result and calculates `NextAttemptAtUtc`.

The Retry Scheduler later selects due channel records and performs another delivery attempt.

Once the maximum attempt count is reached, the channel is marked as dead-lettered and a corresponding Outbox message is created in the same database transaction.

## 5.5 Delivery Guarantees

The initial solution will implement at-least-once event processing with idempotent handling.

Exactly-once delivery to external recipients will not be assumed.

If an external provider accepts a notification but the worker fails before persisting the successful result, duplicate delivery remains possible unless the provider supports idempotency keys.

---

# 6. Notification Provider Architecture

## 6.1 Common Interface

All notification providers will implement a common contract.

Conceptual interface:

```python
from abc import ABC, abstractmethod

class NotificationProvider(ABC):

    @abstractmethod
    async def send(self, payload: dict) -> dict:
        pass
```

The application layer interacts with provider abstractions rather than specific implementations.

## 6.2 Strategy Pattern

The Strategy pattern defines independent delivery behaviors for each communication channel.

The worker selects the required strategy according to the channel record.

## 6.3 Adapter Pattern

Each adapter translates the internal notification payload into the format required by its external provider.

It isolates:

- Provider authentication.
- HTTP request details.
- External API contracts.
- Provider response interpretation.
- Provider-specific exceptions.

## 6.4 Provider Registry

The registry resolves a configured provider implementation.

Example:

```python
providers = {
    "slack": SlackNotifier(),
    "email": EmailNotifier()
}
```

## 6.5 Extensibility

A new Telegram provider will require:

1. Implementing a Telegram adapter.
2. Registering the adapter.
3. Configuring its credentials.
4. Implementing provider-specific validation where necessary.
5. Adding unit and integration tests.

The central dispatch controller and existing provider implementations should remain unchanged.

---

# 7. Error Handling and Resilience

## 7.1 Error Classification

| Error Type | Example | Handling |
|---|---|---|
| Request Validation | Invalid payload. | Reject request. |
| Authentication | Invalid API key. | HTTP 401. |
| Database Availability | SQL Server unavailable. | HTTP 503. |
| Kafka Publication | Broker unavailable. | Keep Outbox record pending. |
| Transient Provider | Temporary network error. | Schedule retry. |
| Permanent Provider | Invalid recipient. | Dead-letter channel. |
| Consumer Failure | Worker crashes. | Kafka redelivery and idempotent processing. |

## 7.2 Retry Policy

The initial retry strategy will use bounded exponential backoff.

Example:

| Attempt | Delay |
|---|---|
| 1 | Immediate |
| 2 | 2 seconds |
| 3 | 4 seconds |
| 4 | 8 seconds |

Maximum attempts and delay limits will be configurable.

The retry counter will be maintained independently for each channel.

## 7.3 Dead Letter Queue

The DLQ receives terminal channel failure events.

A DLQ event is first persisted as an Outbox message.

After successful publication, the message is marked as published.

This prevents DLQ publication from relying on an uncoordinated direct database-plus-Kafka operation.

## 7.4 Idempotency

The platform will use:

- External EventId.
- Internal NotificationId.
- Request SHA-256 hash.
- Unique channel records.
- Unique channel attempt numbers.
- Persistent notification states.
- Provider idempotency keys when supported.

## 7.5 Rate Limiting

The API will enforce request limits.

Each provider adapter will also apply provider-specific concurrency and rate limits.

---

# 8. Database Architecture

SQL Server is the primary persistence layer.

The initial model contains four core entities:

| Entity | Responsibility |
|---|---|
| Notifications | Original requests and overall status. |
| NotificationChannels | Requested channels and independent states. |
| NotificationAttempts | Individual provider execution history. |
| OutboxMessages | Events awaiting Kafka publication. |

A notification can generate multiple Outbox messages over its lifecycle, including the original notification event and channel-level DLQ events.

See the [Entity Relationship Diagram](diagrams/06-entity-relationship.md).

## 8.1 Data Integrity

The database will enforce:

- Primary keys.
- Foreign keys.
- Unique event identifiers.
- Unique notification-channel combinations.
- Unique attempt numbers per channel.
- Unique Outbox message identifiers.
- Valid status values.
- Valid JSON payloads.

## 8.2 Transaction Boundaries

Database transactions will be used for:

- Initial notification acceptance.
- Outbox message creation.
- Channel state transitions.
- Delivery attempt persistence.
- DLQ Outbox message creation.
- Outbox publication status updates.

The database and Kafka will not participate in a distributed transaction.

---

# 9. API Architecture

## 9.1 Dispatch Endpoint

The single notification ingestion endpoint is:

`POST /v1/notifications/dispatch`

It accepts:

- event_id
- event_type
- channels
- payload
- metadata

## 9.2 Response Semantics

The API returns HTTP 202 Accepted after durable persistence in SQL Server.

A Kafka outage must not prevent successful acceptance while SQL Server is available and the Outbox transaction can be committed.

A SQL Server failure must prevent successful acceptance.

## 9.3 Monitoring Endpoints

Read-only endpoints will support the React dashboard.

Examples:

- `GET /v1/notifications`
- `GET /v1/notifications/{notification_id}`

These endpoints do not create or dispatch notification requests.

The full contract is defined in [API_CONTRACT.md](API_CONTRACT.md).

---

# 10. Deployment Architecture

## 10.1 Containerized Development Environment

Docker Compose will orchestrate:

| Service | Responsibility |
|---|---|
| backend-api | FastAPI application. |
| outbox-publisher | Outbox event publication. |
| notification-worker | Kafka consumption and retry scheduling. |
| kafka | Event streaming infrastructure. |
| sqlserver | Relational database. |
| frontend | React dashboard. |

## 10.2 Networking

Internal application containers will communicate through a dedicated Docker network.

The API will expose its HTTP interface to internal services and the React application.

SQL Server and Kafka will remain infrastructure dependencies and will not be accessed directly by the frontend.

See the [Deployment Diagram](diagrams/05-deployment-diagram.md).

## 10.3 Environment Configuration

Configuration will be supplied through environment variables.

Sensitive credentials must not be committed to Git.

---

# 11. Security Architecture

The implementation will include:

- API Key authentication for internal service requests.
- Environment-based secret management.
- Input validation through Pydantic.
- HTTPS for external provider communication.
- Restricted database permissions.
- Sanitized error messages.
- Controlled monitoring endpoint access.
- No direct frontend access to database credentials or Kafka brokers.

---

# 12. Scalability and Performance

The architecture allows the API and background processing workloads to scale independently.

## 12.1 API Scaling

Multiple API instances can accept requests while sharing the same SQL Server persistence layer.

## 12.2 Worker Scaling

Multiple Notification Worker instances may join the same Kafka consumer group.

Parallelism will depend on the number of Kafka partitions and workload distribution.

## 12.3 Provider Scaling

Each provider adapter can apply independent concurrency limits and rate limiting.

## 12.4 Database Optimization

Indexes, bounded Outbox batches, pagination, and connection pooling will support efficient database operations.

## 12.5 Outbox Scaling

The publisher will use short-lived leases and batched record claiming to coordinate multiple instances without processing the same record concurrently during normal operation.

---

# 13. Monitoring and Observability

The system will implement structured logging and correlation identifiers.

Key metrics:

- Accepted notification count.
- Rejected request count.
- Successful channel deliveries.
- Failed channel deliveries.
- Processing latency.
- Provider response times.
- Pending Outbox count.
- Outbox publication failures.
- Kafka consumer lag.
- Retry count.
- DLQ event count.

The React dashboard will expose the main notification and delivery indicators.

---

# 14. Scalability and Future Improvements

The initial Proof of Concept focuses on the central notification workflow.

Future enhancements may include:

- Telegram and WhatsApp integration.
- Additional SMS and Push providers.
- OpenTelemetry distributed tracing.
- Prometheus and Grafana.
- Provider-specific circuit breakers.
- Schema Registry.
- Scheduled notifications.
- Kubernetes deployment.
- Multi-region architecture.
- Advanced authentication through OAuth2/JWT.

These capabilities are not mandatory for the initial implementation.

---

# 15. Architecture Summary

Notification Hub provides a centralized and extensible platform for asynchronous notification processing.

The architecture separates:

- Request acceptance.
- Transactional persistence.
- Event publication.
- Event consumption.
- Provider execution.
- Retry scheduling.
- Failure management.
- Operational monitoring.

The combination of Clean Architecture principles, Event-Driven Architecture, Strategy, Adapter, Repository, Dependency Injection, Apache Kafka, SQL Server, and Transactional Outbox provides a maintainable technical foundation.

The design ensures that new communication channels can be introduced without modifying the central notification dispatch workflow.

**End of System Architecture Document.**