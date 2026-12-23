# Notification Hub

**Event-Driven Notification Microservice**

Notification Hub is an event-driven microservice designed to centralize notification requests and dispatch events through an extensible, asynchronous processing architecture.

The solution uses Python, FastAPI, Apache Kafka, and Microsoft SQL Server, implementing the Transactional Outbox Pattern to improve message reliability and consistency between database persistence and event publication.

## Architecture

The main processing flow is:

1. A client sends a notification request through the REST API.
2. FastAPI validates the request.
3. The notification and its delivery channels are persisted in SQL Server.
4. An Outbox message is created within the same database transaction.
5. The Outbox Publisher retrieves eligible messages.
6. Events are published to Apache Kafka.
7. Failed publications are retried using an exponential backoff strategy.
8. Messages exceeding the maximum number of attempts are marked as failed.

## Technology Stack

- **Backend:** Python, FastAPI
- **Database:** Microsoft SQL Server
- **Messaging:** Apache Kafka
- **ORM:** SQLAlchemy
- **Database migrations:** Alembic
- **Containerization:** Docker Compose
- **Testing:** Pytest
- **API documentation:** Swagger / OpenAPI

## Main Features

- REST API for notification dispatch.
- Transactional Outbox Pattern.
- Asynchronous event publication through Kafka.
- Repository Pattern.
- Unit of Work Pattern.
- Retry mechanism with exponential backoff.
- Maximum retry attempts and failed message handling.
- Message locking and recovery of expired processing messages.
- SQL Server persistence.
- Automated tests.

## API Endpoint

**POST** `/v1/notifications/dispatch`

Example request:

```json
{
  "event_id": "7c5e8f90-1234-4abc-9def-123456789001",
  "event_type": "USER_WELCOME",
  "channels": ["slack"],
  "payload": {
    "message": "Notification Hub integration test",
    "recipient": "test-user",
    "channel": "general"
  },
  "metadata": {
    "source": "postman",
    "priority": "normal",
    "correlation_id": "postman-test-001"
  }
}
```

Successful response: `202 Accepted`.

## Local Setup

### Requirements

- Python 3.11 or compatible version.
- Docker Desktop.
- Git.
- SQL Server and Kafka running through Docker Compose.

### Environment Configuration

Create a `.env` file using `.env.example` as a template.

Configure your local SQL Server password:

```env
SQLSERVER_SA_PASSWORD=YOUR_LOCAL_PASSWORD
```

Never commit the `.env` file or real credentials.

### Start Infrastructure

From the project root:

```bash
docker compose up -d
```

### Install Backend Dependencies

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment and install dependencies:

```bash
pip install -r requirements.txt
```

### Run the API

```bash
uvicorn app.main:app --reload
```

Swagger documentation:

`http://127.0.0.1:8000/docs`

## Testing

Run the automated test suite from the backend directory:

```bash
pytest -v
```

## Project Documentation

Additional technical documentation is available in the `docs/` directory, including architecture, API contract, data model, and architectural decisions.

## Project Status

The implementation has been validated with API requests through Postman, SQL Server persistence, Kafka event publication, retry handling, and failed message management.

---

**Notification Hub — Technical Assessment Project**