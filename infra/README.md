# SentinelOps Infrastructure

Infrastructure is introduced incrementally so every dependency has a clear
purpose.

Production runs on the self-hosted Coolify target documented in
[`infra/coolify/README.md`](coolify/README.md). The Compose stack in this file is
for local development and verification.

## PostgreSQL

The local database runs from the official PostgreSQL 18 Docker image.
It is exposed on host port `5433` to avoid conflicting with an existing local
PostgreSQL installation on the standard port.

Start it from the repository root:

```bash
docker compose -f infra/compose.yaml up -d postgres
```

Check its status:

```bash
docker compose -f infra/compose.yaml ps
```

Stop the local services without deleting their data:

```bash
docker compose -f infra/compose.yaml down
```

The named Docker volume keeps PostgreSQL data between container restarts.

## Complete local stack

Redis uses the official Redis 7.2 image and is exposed only on host port `6380`
to avoid a common local `6379` conflict. It transports Celery messages; it does
not replace PostgreSQL as the system of record.

Start the complete local stack:

```bash
docker compose -f infra/compose.yaml up -d --build
```

The stack contains:

- one FastAPI process exposed at <http://127.0.0.1:8000>
- one production-built React dashboard at <http://127.0.0.1:8080>
- one Redis broker with append-only persistence and a health check
- one non-root Celery worker with concurrency `1`
- one Celery Beat scheduler
- Prometheus at <http://127.0.0.1:9090>
- Alertmanager at <http://127.0.0.1:9093>
- Grafana at <http://127.0.0.1:3000>

Only one Beat scheduler should run for this schedule. Multiple Beat instances
would publish duplicate dispatcher tasks.

The production web container serves the compiled React application through
Caddy. Requests under `/api` are proxied to the API over the private Compose
network, so browsers use one origin and the API does not need broad CORS rules.
Override `API_UPSTREAM` when the backend has a different internal address.

Inspect logs:

```bash
docker compose -f infra/compose.yaml logs -f web api worker scheduler prometheus alertmanager grafana
```

Stop containers without removing PostgreSQL or Redis volumes:

```bash
docker compose -f infra/compose.yaml down
```

## Prometheus and Grafana

Prometheus scrapes the API's `/metrics` endpoint every five seconds and retains
local data for seven days. Its configuration is stored in
`infra/prometheus/prometheus.yml`.

Prometheus also evaluates three API alerts:

- `SentinelOpsApiDown` when the API cannot be scraped for one minute
- `SentinelOpsApiHighErrorRate` when more than 5% of meaningful traffic returns
  a `5xx` response for five minutes
- `SentinelOpsApiHighLatency` when p95 request latency remains above one second
  for five minutes

The traffic floor on the rate and latency alerts avoids noisy alerts when only
a handful of requests are present. View pending and firing alerts at
<http://127.0.0.1:9090/alerts>. Prometheus forwards firing alerts to
Alertmanager, which groups them by alert name, component, and severity.
Alertmanager provides local inspection and silencing at
<http://127.0.0.1:9093>. Its committed `local-ui-only` receiver deliberately
contains no external integration, so local development never sends unexpected
messages. A deployed environment should supply a separate secret-backed
receiver configuration for email or chat.

### Slack notifications

Slack notifications are opt-in. Create an incoming webhook for the destination
channel, then copy the example secret file and replace its placeholder with the
webhook URL:

```bash
cp infra/secrets/slack_webhook_url.example infra/secrets/slack_webhook_url
```

The real `infra/secrets/slack_webhook_url` file is ignored by Git. Never commit
or paste the webhook URL into Compose or Alertmanager YAML. Start the stack with
the Slack override only after the secret exists:

```bash
docker compose -f infra/compose.yaml -f infra/compose.slack.yaml up -d --build --force-recreate alertmanager prometheus
```

Warnings and critical alerts go to the webhook's configured channel. Firing and
resolved notifications are both sent; Alertmanager still groups and throttles
repeats using the route intervals in the Slack configuration. Return to the
local UI-only receiver by starting Alertmanager again with only the base Compose
file.

Grafana provisions the Prometheus datasource and the **SentinelOps API
Overview** dashboard at startup. No browser setup is required. Anonymous users
have view-only local access, and automatic suggested-plugin downloads are
disabled so startup is reproducible. Use `admin` and the local development
password `sentinelops` to sign in. Override that password before startup when
needed:

```bash
GRAFANA_ADMIN_PASSWORD=choose-a-local-password docker compose -f infra/compose.yaml up -d --build
```

The committed password fallback and anonymous access are local-development
defaults only. A deployed environment must supply a secret, disable anonymous
access unless it is intentional, and place Grafana and Prometheus behind an
authenticated private network or reverse proxy.

Validate the Prometheus configuration inside the running container:

```bash
docker compose -f infra/compose.yaml exec prometheus promtool check config /etc/prometheus/prometheus.yml
docker compose -f infra/compose.yaml exec prometheus promtool test rules /etc/prometheus/tests/api-alerts.test.yml
docker compose -f infra/compose.yaml exec alertmanager amtool check-config /etc/alertmanager/alertmanager.yml
docker compose -f infra/compose.yaml exec alertmanager amtool check-config /etc/alertmanager/alertmanager.slack.yml
```

Prometheus, Alertmanager, and Grafana data use named volumes, so
`docker compose down` keeps them. Add `--volumes` only when intentionally
resetting all local stack data.
