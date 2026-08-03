# SentinelOps

[![API CI](https://github.com/vahidashtari/sentinelops/actions/workflows/api-ci.yml/badge.svg?branch=main)](https://github.com/vahidashtari/sentinelops/actions/workflows/api-ci.yml)
[![Web CI](https://github.com/vahidashtari/sentinelops/actions/workflows/web-ci.yml/badge.svg?branch=main)](https://github.com/vahidashtari/sentinelops/actions/workflows/web-ci.yml)
[![Container Release](https://github.com/vahidashtari/sentinelops/actions/workflows/container-release.yml/badge.svg)](https://github.com/vahidashtari/sentinelops/actions/workflows/container-release.yml)

SentinelOps is a production-minded uptime monitoring and incident management
platform. It checks HTTP services, stores availability and latency results, and
opens or resolves incidents based on consecutive failures and recoveries.

## Project status

The MVP architecture is defined. The FastAPI service exposes tested endpoints
for readiness and complete monitored-service management, including partial
updates and pause or resume behavior. A manual endpoint can safely run an HTTP
health check and persist its result. Celery Beat now discovers due services,
Redis transports the jobs, and a background worker performs scheduled checks.
Three consecutive failures open an incident and two consecutive successes
resolve it. Dashboard-ready APIs expose each service's current state and a
paginated check history without duplicating derived state in the database.
PostgreSQL remains the source of truth and its schema is managed through
Alembic migrations. GitHub Actions validates API quality, tests, and migration
consistency before changes reach the protected `main` branch. The API exposes
Prometheus-compatible request, latency, runtime, and build metrics with bounded
route labels.

Release tags build immutable API and web images in GitHub Actions and publish
them to GitHub Container Registry with version, commit, provenance, and SBOM
metadata. Pull requests build both production Dockerfiles without registry
write access.

The React dashboard now consumes the service overview, paginated check-history,
and incident read models. It presents responsive summary metrics, service
health details, recent checks, and filterable incident history with explicit
loading, empty, and error states.

## MVP goals

- Register an HTTP service to monitor.
- Run health checks on a configurable schedule.
- Store status codes, response times, and check timestamps.
- Show the current state and recent history in a dashboard.
- Open an incident after repeated failures.
- Resolve the incident after the service recovers.

The detailed scope and acceptance criteria are in
[docs/mvp.md](docs/mvp.md).

## Stack

- Web: React, TypeScript, and Vite
- API: Python and FastAPI
- Database: PostgreSQL with SQLAlchemy and Alembic
- Background jobs: Celery Beat, Celery workers, and Redis
- Local infrastructure: Docker Compose
- Production platform: self-hosted Coolify
- Container registry: GitHub Container Registry
- Observability: OpenTelemetry, Prometheus, Alertmanager, and Grafana

## Repository structure

```text
sentinelops/
├── apps/
│   ├── api/          # FastAPI application and domain logic
│   └── web/          # React dashboard
├── docs/             # Product and architecture decisions
├── infra/            # Local and deployment infrastructure
├── .editorconfig
├── .gitignore
└── README.md
```

## Architecture

See [docs/architecture.md](docs/architecture.md) for responsibilities, data
flow, and the planned evolution of the system.

## Deployment

See [docs/deployment.md](docs/deployment.md) for the container release model,
image tags, verification commands, and the boundary between releasing an
artifact and deploying it to an environment.

## Start the API

Development commands and the current API contract are documented in
[apps/api/README.md](apps/api/README.md).
