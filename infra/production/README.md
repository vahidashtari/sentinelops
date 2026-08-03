# Production deployment

This package deploys SentinelOps as one Compose application containing isolated
API, web, worker, scheduler, PostgreSQL, Redis, Caddy, Prometheus, Alertmanager,
and Grafana containers. Only the Caddy gateway publishes host ports.

## One-time server bootstrap

The server must use the x86-64/AMD64 architecture and already have Docker Engine,
Docker Compose, OpenSSL, and curl. The deployment user must own
`/opt/sentinelops` and be allowed to run Docker.

Run the bootstrap script once on the server. It creates strong database and
Grafana passwords in a mode `0600` server-side file and never commits them:

```bash
sudo --preserve-env=SITE_ADDRESS,ACME_EMAIL \
  SITE_ADDRESS=https://sentinelops.example.com \
  ACME_EMAIL=operator@example.com \
  bash production/bootstrap.sh
```

Point the site's DNS record to the server before the first deployment. Caddy
obtains and renews TLS certificates automatically when `SITE_ADDRESS` uses
`https://`.

## Automated releases

The `Production Deployment (SSH)` GitHub Actions workflow packages this directory and
the monitoring configuration, transfers it over SSH, and runs `deploy.sh`.
The script:

1. validates the semantic version;
2. resolves the API and web tags to immutable registry digests;
3. starts PostgreSQL and Redis and waits for them to become healthy;
4. runs `alembic upgrade head` once;
5. rolls out all application and observability services;
6. verifies the public health endpoint and reported version;
7. restores the previous image digests if rollout or health verification fails.

Database migrations are not downgraded automatically. Schema changes must be
backward-compatible with the previous application release so an application
rollback remains safe.

Create a GitHub environment named `production` with these secrets:

- `PRODUCTION_HOST`
- `PRODUCTION_USER`
- `PRODUCTION_SSH_PRIVATE_KEY`
- `PRODUCTION_SSH_KNOWN_HOSTS`

Optional environment variable:

- `PRODUCTION_SSH_PORT` (defaults to `22`)

Repository or environment variables:

- `PRODUCTION_URL` for the full GitHub deployment URL
- `SSH_PRODUCTION_ENABLED=true` to deploy newly published GitHub Releases

Until `SSH_PRODUCTION_ENABLED` is set, release-triggered deployments are skipped.
The workflow can still be started manually with an existing semantic release
tag.

Grafana, Prometheus, Alertmanager, PostgreSQL, and Redis are intentionally not
published to the internet. Use an SSH tunnel when administrative access is
needed.
