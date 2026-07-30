# Minimum Viable Product

## Problem

Small teams need a simple way to know whether their HTTP services are healthy,
how quickly they respond, and when an outage starts or ends.

## Primary user

A developer or system administrator who operates a small number of web
services and needs a clear availability dashboard.

## Core user journey

1. The user registers a service name and URL.
2. SentinelOps periodically sends an HTTP request to the URL.
3. Each result is stored with its status, latency, and timestamp.
4. The dashboard shows the latest state and recent checks.
5. Repeated failures open an incident.
6. A successful recovery check resolves the open incident.

## Functional requirements

### Service management

- Create a monitored service with a name, URL, and check interval.
- List registered services.
- Pause or resume monitoring.
- Delete a service.

### Health checks

- Send an HTTP request with a finite timeout.
- Record the HTTP status code and response time.
- Classify a check as successful or failed.
- Keep check history for each service.

### Incidents

- Open one incident after three consecutive failed checks.
- Do not create duplicate open incidents for the same service.
- Resolve the open incident after two consecutive successful checks.
- Store incident start and resolution timestamps.

### Dashboard

- Show each service as UP, DOWN, PAUSED, or UNKNOWN.
- Show the latest response time and last checked timestamp.
- Show recent check history.
- Show open and resolved incidents.

## Non-functional requirements

- The API must validate all external input.
- Network checks must use timeouts.
- Secrets must never be committed to Git.
- Database changes must use migrations.
- Core incident rules must have automated tests.
- Local development must be reproducible with documented commands.

## Out of scope for the first release

- User accounts and multi-tenancy
- Email, SMS, or chat notifications
- Public status pages
- Kubernetes deployment
- Billing
- AI features
- Monitoring TCP, DNS, or certificate expiry

## MVP acceptance criteria

The MVP is complete when a developer can start the system locally, register a
URL, observe scheduled check results, simulate an outage, see an incident open,
restore the service, and see the incident resolve.

