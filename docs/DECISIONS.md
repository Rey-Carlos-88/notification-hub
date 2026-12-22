# Notification Hub
# Architectural Decision Records (ADR)

| Property | Description |
|---|---|
| Project | Notification Hub |
| Document | Architectural Decision Records |
| Version | 1.0 |
| Status | Proposed |
| Architecture Style | Event-Driven Architecture |
| Backend | Python + FastAPI |
| Frontend | React + TypeScript |
| Messaging | Apache Kafka |
| Database | Microsoft SQL Server |
| Infrastructure | Docker Compose |

---

# 1. Overview

## 1.1 Purpose

This document records the main architectural and technical decisions made during the design of the Notification Hub platform.

Each decision includes its context, the alternatives considered, the selected approach, its justification, and the associated trade-offs.

The purpose is to provide transparency and traceability throughout the development lifecycle.

These decisions also establish a reference for future architectural changes and technical discussions.

## 1.2 Decision Status

The following statuses are used:

| Status | Description |
|---|---|
| Proposed | Decision has been recommended but not yet implemented. |
| Accepted | Decision has been approved for implementation. |
| Rejected | Alternative was evaluated and not selected. |
| Superseded | A previous decision has been replaced. |

The decisions documented in this initial version are proposed design decisions and will be updated as implementation and testing progress.

---

# 2. ADR-001: Adopt Event-Driven Architecture

**Status:** Proposed

## Context

Notification Hub must receive notification requests from multiple internal applications and distribute them through different communication providers.

The system must avoid tight coupling between internal services and external messaging providers.

Notification delivery may involve network latency, provider availability issues, and temporary failures.

A synchronous communication model would force internal applications to wait for notification processing to complete.

## Decision

Adopt an Event-Driven Architecture using asynchronous communication through Apache Kafka.

The API will accept notification requests and persist them before returning HTTP 202 Accepted.

The actual notification delivery will be processed asynchronously by independent workers.

## Alternatives Considered

| Alternative | Advantages | Disadvantages |
|---|---|---|
| Synchronous HTTP | Simple implementation and immediate responses. | Strong coupling and dependency on provider availability. |
| Direct service-to-service communication | Straightforward communication between services. | Increases integration complexity and dependency management. |
| Event-Driven Architecture | Loose coupling and independent processing. | Additional infrastructure and operational complexity. |

## Rationale

Event-Driven Architecture allows the notification acceptance lifecycle to be independent of the actual delivery lifecycle.

Internal applications do not need to know how notifications are delivered or which external provider is responsible for each channel.

This improves:

- Service independence.
- Extensibility.
- Fault isolation.
- Asynchronous processing.
- Independent scaling.

## Trade-offs

The architecture introduces eventual consistency and requires additional infrastructure, monitoring, and event failure management.

Notification status may not immediately reflect the final delivery result after an HTTP request is accepted.

---

# 3. ADR-002: Select Python and FastAPI for the Backend

**Status:** Proposed

## Context

The platform requires a backend capable of exposing REST endpoints, validating structured payloads, integrating with Kafka, managing database transactions, and processing asynchronous operations.

The selected technology must support modular architecture, dependency injection, testing, and maintainability.

## Decision

Use Python as the backend programming language and FastAPI as the REST API framework.

Pydantic will be used for request and event validation.

## Alternatives Considered

| Technology | Advantages | Disadvantages |
|---|---|---|
| FastAPI | Type hints, asynchronous support, Pydantic integration, automatic OpenAPI documentation. | Requires understanding of asynchronous programming and dependency management. |
| Flask | Lightweight and flexible. | Requires additional configuration for validation, dependency management, and API documentation. |
| Node.js / Express | Large ecosystem and asynchronous processing. | Different backend technology stack and additional implementation choices. |
| .NET Core | Strong typing, mature enterprise ecosystem, and dependency injection. | Would introduce a different implementation language from the selected Python requirement. |

## Rationale

FastAPI provides integrated request validation, dependency injection, asynchronous endpoint support, and automatic OpenAPI documentation.

Python also provides suitable libraries for Kafka integration, SQL Server connectivity, automated testing, and external provider communication.

## Trade-offs

Python introduces runtime typing limitations compared with statically compiled languages.

These limitations will be mitigated through type annotations, Pydantic validation, automated tests, and static analysis tools.

The application will use asynchronous interfaces where they provide practical benefits and compatible database and messaging integrations.

---

# 4. ADR-003: Select Apache Kafka as the Messaging Infrastructure

**Status:** Proposed

## Context

The Notification Hub must distribute notification events to independent workers and support asynchronous processing.

The platform should allow internal services to submit requests without waiting for external notification providers.

The messaging infrastructure must support event persistence, independent consumers, and future scalability.

## Decision

Use Apache Kafka as the primary messaging infrastructure.

The initial implementation will define:

- `notification.events`
- `notification.events.dlq`

An Outbox Publisher will act as the Kafka producer.

Notification Workers will consume events from Kafka.

## Alternatives Considered

| Technology | Advantages | Disadvantages |
|---|---|---|
| Apache Kafka | Durable event streams, consumer groups, replay capabilities, and scalable partitioned processing. | Higher operational and configuration complexity. |
| RabbitMQ | Flexible routing, traditional message queues, acknowledgments, and relatively straightforward task distribution. | Different processing and replay model; additional queue and routing management. |
| gRPC | Efficient service-to-service communication and strongly defined contracts. | Request-response communication does not provide the same durable event distribution model. |
| Direct HTTP | Simple integration and implementation. | Strong dependency on destination availability and synchronous response handling. |

## Rationale

Kafka was selected because the primary requirement is asynchronous event distribution with independent consumers.

Its consumer group model enables notification processing capacity to increase independently from the API.

Kafka also provides event retention and replay capabilities, which may be useful for operational recovery and future processing requirements.

## Trade-offs

Kafka introduces operational complexity and requires additional infrastructure configuration.

The Proof of Concept will use a limited number of topics and consumers to keep the initial implementation manageable.

Kafka will not be treated as a substitute for database persistence or business-level idempotency.

---

# 5. ADR-004: Select Microsoft SQL Server as the Primary Database

**Status:** Proposed

## Context

The system must persist notification requests, delivery statuses, processing attempts, and Outbox records.

The data model contains relationships between notifications, channels, attempts, and event publication records.

Transactional consistency and referential integrity are important requirements.

## Decision

Use Microsoft SQL Server as the primary relational database.

SQLAlchemy will provide the application persistence abstraction.

## Alternatives Considered

| Database | Advantages | Disadvantages |
|---|---|---|
| Microsoft SQL Server | Relational integrity, transactional processing, indexes, and mature tooling. | Requires database administration and resource configuration. |
| PostgreSQL | Strong relational capabilities, transactions, and JSON support. | Different database platform from the selected project requirement. |
| MongoDB | Flexible document storage and schema evolution. | Relational integrity and transactional relationships would require additional application-level management. |

## Rationale

Notification data has clearly defined relationships and requires transactional operations across multiple records.

SQL Server provides relational constraints, transaction support, and indexing capabilities suitable for these requirements.

The database will support atomic persistence of notification records and their corresponding Outbox events.

## Trade-offs

A relational model requires more explicit schema design and database migrations when structural changes are introduced.

The flexibility of arbitrary event payloads will be maintained through JSON columns while frequently queried business attributes remain relational.

---

# 6. ADR-005: Adopt the Transactional Outbox Pattern

**Status:** Proposed

## Context

The application must persist notification requests in SQL Server and publish their corresponding events to Kafka.

These two operations involve independent infrastructure components.

A failure occurring between the database commit and Kafka publication could create inconsistent processing states.

For example:

- SQL Server successfully stores the notification.
- Kafka becomes unavailable.
- Event publication fails.

The notification would remain persisted without being distributed for processing.

## Decision

Implement the Transactional Outbox pattern.

The notification record, requested channel records, and Outbox message will be persisted inside the same SQL Server transaction.

An independent Outbox Publisher will retrieve unpublished records and send events to Kafka.

## Alternatives Considered

| Approach | Advantages | Disadvantages |
|---|---|---|
| Direct database and Kafka publication | Simple initial implementation. | Risk of inconsistent state between SQL Server and Kafka. |
| Distributed transaction | Coordinates multiple systems in a transaction. | Additional implementation and operational complexity. |
| Transactional Outbox | Reliable event publication through local database transactions. | Requires polling, publication tracking, and duplicate handling. |

## Rationale

The Transactional Outbox pattern solves the dual-write problem without requiring a distributed transaction between SQL Server and Kafka.

It ensures that accepted notification requests and their corresponding Outbox records are committed atomically.

## Trade-offs

The pattern introduces an additional publisher process and requires management of pending records, retries, publication leases, and monitoring.

Event publication may occur more than once when Kafka acknowledges a message but the publisher fails before updating the corresponding Outbox record.

Therefore, duplicate event handling is required.

---

# 7. ADR-006: Use At-Least-Once Processing with Idempotency

**Status:** Proposed

## Context

Kafka consumers may receive the same event more than once when processing fails before the corresponding offset is committed.

External notification providers may also have independent retry and response behavior.

The application must avoid unnecessary duplicate notification deliveries.

## Decision

Use an at-least-once processing model combined with request-level and channel-level idempotency.

The system will implement:

- Unique external event identifiers.
- Unique notification identifiers.
- Request payload hashing.
- Channel-specific delivery records.
- Persistent attempt history.
- Provider-level idempotency keys when supported.

## Alternatives Considered

| Approach | Advantages | Disadvantages |
|---|---|---|
| At-most-once | Prevents repeated processing attempts. | Messages may be lost. |
| At-least-once with idempotency | Supports recovery and controlled redelivery. | Requires duplicate detection and idempotent operations. |
| Exactly-once external delivery | Attractive delivery guarantee. | Cannot be generally guaranteed across independent external providers and database operations. |

## Rationale

At-least-once processing provides better recovery characteristics when workers fail or messages must be redelivered.

Idempotency prevents the same logical notification from being unnecessarily processed again.

## Trade-offs

The application must carefully coordinate provider execution, database updates, and Kafka acknowledgments.

If an external provider accepts a notification but the worker fails before persisting that result, a subsequent retry may send the notification again.

This risk will be mitigated through provider idempotency keys whenever available.

The system will not claim guaranteed exactly-once delivery to recipients.

---

# 8. ADR-007: Use Strategy, Adapter, and Provider Registry Patterns

**Status:** Proposed

## Context

The system must support multiple notification channels such as Slack, Email, SMS, Telegram, and Push.

Each provider may require different credentials, payload formats, API endpoints, and error-handling mechanisms.

The core dispatch logic should not depend directly on individual provider implementations.

## Decision

Implement a common notification provider interface using the Strategy and Adapter patterns.

Use a Provider Registry to resolve the correct provider implementation at runtime.

## Alternatives Considered

| Approach | Advantages | Disadvantages |
|---|---|---|
| Conditional statements | Simple for a very small number of channels. | Increasing complexity and coupling as providers grow. |
| Strategy + Registry + Adapter | Independent provider implementations and centralized resolution. | Introduces additional abstractions and components. |
| Provider-specific controllers | Direct separation of provider endpoints. | Violates the single dispatch entry point requirement. |

## Rationale

The selected patterns support the Open/Closed Principle.

New providers can be incorporated through new implementations without modifying the central notification dispatch controller.

### Strategy Pattern

Defines interchangeable notification delivery behaviors.

### Adapter Pattern

Encapsulates external provider communication and translates internal notification contracts into provider-specific requests.

### Provider Registry

Resolves the correct provider implementation based on the requested channel.

## Trade-offs

The design introduces additional interfaces and configuration.

For a small Proof of Concept, this may initially appear more complex than using conditional statements.

However, it provides a cleaner extension strategy as the number of communication channels increases.

---

# 9. ADR-008: Apply Layered Architecture with Clean Architecture Principles

**Status:** Proposed

## Context

The system contains business rules, API controllers, messaging operations, persistence, and external provider integrations.

Mixing these responsibilities would increase coupling and make individual components harder to test and maintain.

## Decision

Organize the backend using a layered architecture inspired by Clean Architecture principles.

The main layers will be:

- API Layer.
- Application Layer.
- Domain Layer.
- Infrastructure Layer.

The domain and application layers will not depend directly on infrastructure-specific implementations.

## Alternatives Considered

| Approach | Advantages | Disadvantages |
|---|---|---|
| Monolithic structure without clear boundaries | Fast initial implementation. | Higher coupling and difficult maintenance. |
| Layered Architecture | Clear separation of responsibilities. | Requires appropriate dependency direction. |
| Microservice per notification channel | Independent channel deployment. | Unnecessary infrastructure and deployment complexity for the initial scope. |

## Rationale

The selected architecture isolates business rules from infrastructure details.

This enables independent testing and allows changes in database technology or provider integration without rewriting the business logic.

The initial implementation will remain one deployable Notification Hub solution with separate API and background worker processes.

## Trade-offs

Additional interfaces and modules require more initial design and implementation effort.

The architecture will avoid unnecessary abstractions that do not provide clear business or technical value.

---

# 10. ADR-009: Use SQLAlchemy and the Repository Pattern

**Status:** Proposed

## Context

The application needs consistent database access across the API, Outbox Publisher, and Notification Workers.

Database operations should remain independent of notification business rules.

## Decision

Use SQLAlchemy for relational mapping and database operations, combined with dedicated Repository interfaces.

The implementation will use explicit transaction boundaries and parameterized database operations.

## Alternatives Considered

| Approach | Advantages | Disadvantages |
|---|---|---|
| Raw SQL throughout the application | Direct control over database queries. | Database operations become distributed across business components. |
| SQLAlchemy | Object-relational mapping, transaction management, and query abstraction. | Requires ORM knowledge and careful query management. |
| Dapper or another micro-ORM | Lightweight database access and SQL control. | Different ecosystem and additional integration choices for the Python application. |

## Rationale

SQLAlchemy provides a mature persistence solution for Python applications.

The Repository Pattern allows the application layer to depend on defined contracts instead of database-specific implementations.

## Trade-offs

An ORM may introduce additional abstraction and query-generation complexity.

Performance-critical queries, such as Outbox record claiming, may use carefully controlled SQL statements where appropriate.

---

# 11. ADR-010: Use React and TypeScript for the Monitoring Dashboard

**Status:** Proposed

## Context

The platform requires a monitoring interface to visualize notification history, statuses, channels, and delivery failures.

The frontend must communicate with the backend without having direct access to messaging infrastructure or database credentials.

## Decision

Use React with TypeScript to implement the administrative monitoring dashboard.

The frontend will communicate with the Notification API through HTTP.

## Alternatives Considered

| Technology | Advantages | Disadvantages |
|---|---|---|
| React + TypeScript | Component reuse, strong typing, and modular UI development. | Requires frontend state and component management. |
| Angular | Integrated framework with extensive tooling. | More framework configuration and structure for the initial dashboard. |
| Plain JavaScript | Simple initial setup. | Fewer compile-time guarantees for API contracts and component properties. |

## Rationale

React provides reusable components and a flexible approach to building monitoring interfaces.

TypeScript introduces static type checking and improves maintainability when consuming backend API contracts.

## Trade-offs

The frontend introduces an additional build system and dependency ecosystem.

The dashboard will remain separate from the notification processing infrastructure and will not connect directly to Kafka or SQL Server.

---

# 12. ADR-011: Use Docker Compose for Local Infrastructure

**Status:** Proposed

## Context

The application requires several independent components, including FastAPI, Kafka, SQL Server, and React.

The development environment must be reproducible and easy to configure.

## Decision

Use Docker Compose to orchestrate the local development environment.

The initial configuration will include:

- Backend API.
- Outbox Publisher.
- Notification Worker.
- Apache Kafka.
- Microsoft SQL Server.
- React Dashboard.

## Alternatives Considered

| Alternative | Advantages | Disadvantages |
|---|---|---|
| Manual installation | Direct environment control. | More configuration differences between developer machines. |
| Docker Compose | Reproducible multi-container environment. | Requires Docker resources and container configuration. |
| Kubernetes | Advanced orchestration and scaling capabilities. | Excessive infrastructure complexity for the initial Proof of Concept. |

## Rationale

Docker Compose allows the required services to be started through a unified configuration.

It simplifies environment setup, testing, and demonstration of the complete application.

## Trade-offs

Docker Compose is intended for development and local demonstrations.

It does not provide the high availability, orchestration, or infrastructure management required for a production-scale deployment.

---

# 13. ADR-012: Expose a Single Notification Dispatch Endpoint

**Status:** Proposed

## Context

A primary functional requirement is to centralize notification requests through a single entry point.

Internal services must not implement separate API integrations for each communication channel.

## Decision

Expose one HTTP endpoint for all notification dispatch requests:

`POST /v1/notifications/dispatch`

The request payload will define:

- Event type.
- Requested channels.
- Event-specific payload.
- Optional metadata.

Additional read-only API endpoints will be provided for notification monitoring and dashboard queries.

## Alternatives Considered

| Approach | Advantages | Disadvantages |
|---|---|---|
| Separate endpoint per channel | Simple and explicit provider-specific requests. | Duplicates dispatch logic and increases coupling. |
| Single dispatch endpoint | Centralized routing and consistent contracts. | Requires structured validation and provider resolution. |

## Rationale

The single endpoint directly satisfies the functional requirements of the evaluation.

It allows the Notification Hub to determine which providers must execute without forcing internal applications to know their implementation details.

The architecture also permits future channels to be added without introducing new dispatch endpoints.

## Trade-offs

The endpoint requires a flexible and well-defined event contract.

Event-specific payload validation must be handled carefully to avoid accepting incompatible or incomplete requests.

Read-only monitoring endpoints do not violate the single dispatch entry point requirement.

---

# 14. Cross-Cutting Architectural Decisions

The following decisions apply across multiple components.

## 14.1 Asynchronous Notification Delivery

The API will acknowledge requests after durable persistence instead of waiting for provider execution.

**Benefit:** Internal services remain independent of external notification latency.

**Trade-off:** Final delivery status becomes eventually consistent.

## 14.2 Independent Channel Processing

Each requested communication channel will maintain its own delivery state and attempt history.

**Benefit:** Failure in one provider does not require repeating successful deliveries through other providers.

**Trade-off:** The application must manage multiple related delivery states.

## 14.3 UTC Timestamps

All timestamps will be stored and exchanged using UTC.

**Benefit:** Consistent time interpretation across distributed services and environments.

**Trade-off:** The frontend must convert timestamps to the appropriate local timezone for display.

## 14.4 Structured Logging and Correlation

Each notification will include identifiers that allow related operations to be traced across the API, Outbox Publisher, Kafka, and Notification Workers.

**Benefit:** Improved operational troubleshooting.

**Trade-off:** Logging and monitoring require consistent implementation across components.

## 14.5 Environment-Based Configuration

Database credentials, API keys, Kafka configuration, and provider secrets will be provided through environment variables.

**Benefit:** Separation of configuration and application code.

**Trade-off:** Each execution environment must provide the correct configuration.

---

# 15. Summary of Architectural Decisions

| ADR | Decision | Selected Technology or Pattern |
|---|---|---|
| ADR-001 | Architectural style | Event-Driven Architecture |
| ADR-002 | Backend framework | Python + FastAPI |
| ADR-003 | Messaging infrastructure | Apache Kafka |
| ADR-004 | Database | Microsoft SQL Server |
| ADR-005 | Event publication consistency | Transactional Outbox |
| ADR-006 | Processing guarantees | At-least-once + Idempotency |
| ADR-007 | Provider extensibility | Strategy + Adapter + Registry |
| ADR-008 | Application structure | Layered Architecture / Clean Architecture principles |
| ADR-009 | Persistence abstraction | SQLAlchemy + Repository |
| ADR-010 | Frontend | React + TypeScript |
| ADR-011 | Development infrastructure | Docker Compose |
| ADR-012 | Notification ingestion | Single Dispatch Endpoint |

---

# 16. Final Considerations

The architectural decisions documented in this file establish the technical foundation for the Notification Hub Proof of Concept.

The selected technologies and patterns prioritize asynchronous processing, extensibility, transactional consistency, maintainability, and separation of responsibilities.

Each decision includes its associated trade-offs so that future implementation changes can be evaluated against the original architectural context.

These records will be updated as implementation, testing, and technical validation progress.

**End of Architectural Decision Records.**