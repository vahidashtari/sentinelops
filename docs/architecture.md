# Architecture

## Design principle

SentinelOps starts as a modular monorepo. The web application, API, worker, and
infrastructure remain clearly separated, while one repository keeps local
development and coordinated changes simple.

## System context

```mermaid
flowchart LR
    User["Developer or administrator"] --> Web["React dashboard"]
    Web --> API["FastAPI service"]
    API --> Database[("PostgreSQL")]
    Worker["Background worker"] --> Target["Monitored HTTP service"]
    Worker --> Database
    Worker --> Queue[("Redis")]
    API --> Queue
```

## Component responsibilities

### Web application

- Presents services, check history, and incidents.
- Sends validated user actions to the API.
- Does not contain incident or monitoring business rules.

### API

- Validates requests and exposes HTTP endpoints.
- Owns service and incident business rules.
- Reads and writes application data through repositories so HTTP concerns stay
  separate from persistence details.
- Runs the MVP's manual health check so the transport and persistence behavior
  can be validated before background infrastructure is introduced.
- Enqueues monitoring work instead of performing slow network checks inside
  user-facing requests once scheduled monitoring is added.

### Worker

- Executes scheduled HTTP checks outside the API request cycle.
- Applies timeouts and records check results.
- Evaluates failure and recovery thresholds.
- Opens and resolves incidents transactionally.

### PostgreSQL

- Is the source of truth for services, checks, and incidents.
- Uses Alembic migrations for every schema change.

### Redis

- Brokers background jobs between the API or scheduler and Celery workers.
- Is not the source of truth for monitoring history.

## Initial data model

### Service

- `id`
- `name`
- `url`
- `check_interval_seconds`
- `is_active`
- `created_at`
- `updated_at`

### CheckResult

- `id`
- `service_id`
- `status`
- `status_code`
- `response_time_ms`
- `error_message`
- `checked_at`

### Incident

- `id`
- `service_id`
- `status`
- `started_at`
- `resolved_at`

## Health-check flow

```mermaid
sequenceDiagram
    participant Scheduler
    participant Queue as Redis queue
    participant Worker
    participant Target as Target service
    participant DB as PostgreSQL

    Scheduler->>Queue: Enqueue due service check
    Queue->>Worker: Deliver check job
    Worker->>Target: HTTP request with timeout
    Target-->>Worker: Response or network error
    Worker->>DB: Store check result
    Worker->>DB: Evaluate and update incident
```

## Why checks do not run inside the API

An external service may be slow or unavailable. Running its check inside an API
request would keep the user request open, reduce API capacity, and make retries
harder. The manual endpoint is an intentional learning-stage exception with a
strict timeout. A background worker will isolate that unreliable network
operation for scheduled production checks.

## Outbound request safety

The manual checker resolves the target before connecting and rejects any target
that resolves to a non-public IPv4 or IPv6 address. Redirects are not followed,
URL credentials are rejected, and proxy environment variables are ignored.
These application checks reduce SSRF risk. A production deployment should also
enforce outbound network policy because DNS can change between validation and
connection.

## Delivery stages

1. Build a small FastAPI application with a health endpoint.
2. Add PostgreSQL, SQLAlchemy models, and migrations.
3. Add service CRUD endpoints.
4. Implement one manual health check.
5. Add Redis, Celery, and scheduled checks.
6. Implement incident rules and tests.
7. Build the React dashboard.
8. Add observability and deployment automation.
