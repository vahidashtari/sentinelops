# Coolify production deployment

This is the primary production target for SentinelOps. Coolify owns TLS and
public routing, while this Compose application runs the web, API, migration,
worker, scheduler, and observability containers. PostgreSQL and Redis remain
standalone Coolify resources so their lifecycle and backups are independent
from application deployments.

## 1. Create the data resources

Create a PostgreSQL database and a Redis database in the same Coolify project
and production environment as the application. Use the internal connection
URLs shown by Coolify; do not make either database publicly accessible.

Enable **Connect to Predefined Network** on the application so its containers
can reach those standalone resources. Save these application environment
variables with their internal URLs:

- `DATABASE_URL`: change Coolify's PostgreSQL scheme to
  `postgresql+psycopg://` while preserving its user, password, host, port, and
  database name.
- `CELERY_BROKER_URL`: the internal Redis URL, normally ending in `/0`.

Configure scheduled PostgreSQL backups before the first production deployment.
Keep at least seven daily backups and add an S3-compatible remote destination
when one is available. Redis stores Celery messages rather than authoritative
product data, so persistence is useful but PostgreSQL is the required backup.

## 2. Create the Compose application

Create a **Public Repository** application with these values:

- Repository: `https://github.com/vahidashtari/sentinelops`
- Branch: `main`
- Build pack: `Docker Compose`
- Base directory: `/`
- Compose location: `/infra/coolify/compose.yaml`

Set the required environment variables before the first deployment:

- `API_IMAGE`: an existing immutable API reference, initially the current
  released tag and digest.
- `WEB_IMAGE`: the matching immutable web reference.
- `DATABASE_URL`: the standalone PostgreSQL internal connection URL.
- `CELERY_BROKER_URL`: the standalone Redis internal connection URL.
- `GRAFANA_ADMIN_PASSWORD`: a unique generated password.

The image values must use the form
`ghcr.io/vahidashtari/sentinelops-api:vX.Y.Z@sha256:<digest>` and its matching
web image. The GitHub workflow updates only these two values on future releases.

Assign `https://sentinelops.vahidashtari.dev:8080` to the `web` service. The
`:8080` tells the Coolify proxy which container port to use; visitors still use
the normal HTTPS URL without a port. Do not assign domains or publish ports for
API, PostgreSQL, Redis, Prometheus, Alertmanager, or Grafana.

The one-shot `migrate` service applies Alembic migrations before API processes
start and is intentionally excluded from Coolify's overall health calculation.
Database migrations must remain backward-compatible because application image
rollback does not downgrade the database schema.

## 3. Connect GitHub deployment automation

In Coolify, create a dedicated API token with only read, write, and deploy
permissions. Do not use a root token. Create a protected GitHub environment
named `production` and add:

Secret:

- `COOLIFY_API_TOKEN`

Environment variables:

- `COOLIFY_API_URL`: the public HTTPS origin of the Coolify dashboard, without
  `/api/v1`.
- `COOLIFY_RESOURCE_UUID`: the UUID of the SentinelOps Compose application.
- `PRODUCTION_URL`: `https://sentinelops.vahidashtari.dev`.
- `COOLIFY_ENABLED`: set to `true` only after the first manual deployment is
  healthy.

The `Production Deployment (Coolify)` workflow resolves the released API and
web tags to immutable registry digests, updates the two Coolify variables,
queues the deployment, waits for Coolify to finish, and verifies `/api/health`.
If rollout or verification fails, it restores the previous image references
and asks Coolify to redeploy them.

The first deployment should be started manually in Coolify. After it is healthy,
run the GitHub workflow manually with the current release to validate API access.
Only then enable automatic deployments for newly published releases.

## Operational checks

After every infrastructure change, verify:

1. `https://sentinelops.vahidashtari.dev` loads over a valid TLS certificate.
2. `/api/health` reports `status: ok` and the expected semantic version.
3. API, web, worker, scheduler, Prometheus, Alertmanager, and Grafana are healthy.
4. The migration container completed successfully.
5. A PostgreSQL backup completed and can be downloaded from its remote storage.

Monitoring services are private by default. Use Coolify's terminal or a
short-lived authenticated route for administrative access rather than exposing
them permanently.
