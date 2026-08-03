# Architecture

## Design principle

SentinelOps starts as a modular monorepo. The web application, API, worker, and
infrastructure remain clearly separated, while one repository keeps local
development and coordinated changes simple.

## System context

```mermaid
flowchart LR
    User["Developer or administrator"] --> Web["React dashboard"]
    Web -->|"Proxy /api"| API["FastAPI service"]
    User --> Grafana["Grafana dashboards"]
    Grafana --> Prometheus["Prometheus"]
    Prometheus -->|"Scrape /metrics"| API
    Prometheus -->|"Forward firing alerts"| Alertmanager["Alertmanager"]
    User -->|"Inspect and silence alerts"| Alertmanager
    API --> Database[("PostgreSQL")]
    Scheduler["Celery Beat scheduler"] --> Database
    Scheduler --> Queue[("Redis")]
    Queue --> Worker["Celery worker"]
    Worker --> Target["Monitored HTTP service"]
    Worker --> Database
```

## Component responsibilities

### Web application

- Presents services, check history, and incidents.
- Sends validated user actions to the API.
- Does not contain incident or monitoring business rules.
- Compiles to static assets served by an unprivileged Caddy container in
  production, with same-origin API proxying configured at runtime.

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
- Revalidates that a queued service is still active and due before checking it.
- Evaluates failure and recovery thresholds.
- Opens and resolves incidents transactionally.

### Scheduler

- Publishes one dispatcher task every 10 seconds.
- Queries PostgreSQL for active services whose interval has elapsed.
- Publishes only service UUIDs, not full service records, so the worker reloads
  current state from the source of truth.

### PostgreSQL

- Is the source of truth for services, checks, and incidents.
- Uses Alembic migrations for every schema change.

### Dashboard read model

The dashboard API derives a service's current state from its `is_active` flag
and latest immutable check result. It does not persist a separate current-status
column that could drift from check history. A window-function query selects one
latest check per service in a single database round trip. Check history is
returned newest first with bounded offset pagination.

The React client uses hash-based routes for overview, service history, and
incidents. This keeps deep links compatible with static hosting while the API
remains the owner of monitoring and incident state.

### API observability

Each API process owns an isolated Prometheus registry. A lightweight ASGI
middleware records completed request counts, duration histograms, and in-flight
request gauges. Metrics use route templates rather than concrete resource IDs,
which prevents unbounded label cardinality. The scrape endpoint and health
probes are excluded so infrastructure polling does not distort application
traffic.

In-memory metrics describe only the API process that exposes them. Celery worker
and scheduler telemetry must be exported from those processes or sent through
an OpenTelemetry Collector; the API cannot reliably report another process's
memory-only counters.

### Prometheus, Alertmanager, and Grafana

Prometheus pulls API metrics over the private Compose network every five
seconds and persists seven days of local time-series data. Grafana queries
Prometheus through a provisioned server-side datasource; browsers never need
direct network access to Prometheus. Dashboard and datasource definitions are
versioned with the application so a fresh environment reproduces the same
operational view without manual setup.

Prometheus evaluates versioned alert rules and forwards firing alerts to
Alertmanager. Alertmanager groups repeated instances, controls notification
frequency, and stores local silences. The development receiver intentionally
does not contact an external system; production notification destinations and
their credentials belong in a deployment-specific secret-backed configuration.

### Container release

The API, worker, and scheduler share one Python image and select their process
through different runtime commands. The web image uses a multi-stage build and
contains only compiled assets plus Caddy. Release tags publish both images to
GitHub Container Registry with immutable version and commit tags, BuildKit
provenance, and software bills of materials. Pull requests build the images but
cannot write packages, keeping untrusted changes away from registry credentials.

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
    participant Beat as Celery Beat
    participant Queue as Redis queue
    participant Worker
    participant Target as Target service
    participant DB as PostgreSQL

    Beat->>Queue: Enqueue dispatcher every 10 seconds
    Queue->>Worker: Deliver dispatcher
    Worker->>DB: Find active due services
    Worker->>Queue: Enqueue one job per service UUID
    Queue->>Worker: Deliver check job
    Worker->>DB: Revalidate active and due state
    Worker->>Target: HTTP request with timeout
    Target-->>Worker: Response or network error
    Worker->>DB: Store check result
    Worker->>DB: Evaluate and update incident
```

## Incident state machine

```mermaid
stateDiagram-v2
    [*] --> Healthy
    Healthy --> Healthy: Fewer than 3 consecutive failures
    Healthy --> IncidentOpen: 3 consecutive failures
    IncidentOpen --> IncidentOpen: Failure or fewer than 2 successes
    IncidentOpen --> Recovered: 2 consecutive successes
    Recovered --> IncidentOpen: A later sequence reaches 3 failures
```

Check persistence and incident evaluation share one database transaction. A
row lock serializes evaluation for one service, while a partial unique index is
the final database guarantee that a service cannot have two open incidents.

## Why checks do not run inside the API

An external service may be slow or unavailable. Running its check inside an API
request would keep the user request open, reduce API capacity, and make retries
harder. The manual endpoint is an intentional operator action with a strict
timeout. Scheduled checks now run in a separate Celery worker so slow targets do
not consume API request capacity.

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
7. Add dashboard-ready service overview and check-history APIs.
8. Build the React dashboard with overview, history, and incident views.
9. Expose bounded-cardinality API metrics.
10. Scrape and visualize system metrics with Prometheus and Grafana.
11. Detect, group, and silence operational alerts with Prometheus and
    Alertmanager.
12. Build and publish versioned production containers.
13. Deploy released containers with migrations, health checks, and rollback.
