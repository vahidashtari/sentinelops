# Deployment

## Build, release, and deploy are different operations

- **Build** turns source code into a container image.
- **Release** assigns an immutable version to a tested image and publishes it.
- **Deploy** runs one released image in a specific environment.

Keeping these operations separate ensures staging and production run the same
artifact. A deployment must select an existing image digest; it must not rebuild
the application from a moving branch.

## Published images

The `Container Release` GitHub Actions workflow publishes:

- `ghcr.io/vahidashtari/sentinelops-api`
- `ghcr.io/vahidashtari/sentinelops-web`

The API image is reused for the HTTP API, Celery worker, and Celery Beat
scheduler. Each deployment selects a different command while keeping the code
and dependencies identical. The web image contains compiled React assets and an
unprivileged Caddy runtime that proxies `/api` to `API_UPSTREAM`.

## Workflow safety

Pull requests only build the two Dockerfiles. That job has read-only repository
permission and cannot write packages. A tag matching `vMAJOR.MINOR.PATCH`
publishes images with package-write permission.

The workflow can also be started manually with an existing release tag. Manual
publishing is useful for recovering a missing registry artifact, but it does not
move the `latest` tag. A newly pushed version tag publishes these aliases:

- `v0.4.0`: exact Git tag
- `0.4.0`: exact semantic version
- `0.4`: compatible minor line
- `sha-...`: source commit
- `latest`: most recently tagged stable release

Each published image includes OCI source metadata, BuildKit provenance, and an
SBOM. Deployments should pin the exact version or digest instead of `latest`.

## Local production-image verification

Build both images from the repository root:

```bash
docker build -t sentinelops-api:local apps/api
docker build -t sentinelops-web:local apps/web
```

The complete Compose stack builds the same Dockerfiles and exposes the
production web server at <http://127.0.0.1:8080>:

```bash
docker compose -f infra/compose.yaml up -d --build
curl http://127.0.0.1:8080/api/health
```

## Production deployment automation

Production is one deployment composed of multiple isolated containers, not one
container containing every process. Coolify coordinates those containers while
retaining independent health checks, data volumes, and restart behavior.

## Primary target: Coolify

The primary target is the existing Coolify installation serving
`sentinelops.vahidashtari.dev`. Coolify owns public routing and TLS. PostgreSQL
and Redis are standalone Coolify resources, while one Compose application runs
the API, web, migration, worker, scheduler, Prometheus, Alertmanager, and Grafana
services.

The `Production Deployment (Coolify)` workflow selects existing release images
by immutable registry digest, updates the application through the Coolify API,
waits for the deployment, and verifies the public health endpoint. If deployment
or verification fails, it restores the previous image references and triggers a
rollback deployment. Release-triggered deployment remains disabled until
`COOLIFY_ENABLED=true` is configured in the protected GitHub `production`
environment.

See [`infra/coolify/README.md`](../infra/coolify/README.md) for the Coolify setup,
database backup, domain, and GitHub environment contract.

## Fallback target: standalone Docker host

The provider-neutral package in `infra/production` targets a single Docker host.
It generates secrets on the server, runs Alembic migrations once per release,
pins application images to registry digests, verifies the public health endpoint,
and rolls application containers back to the previous digests on failure.

The `Production Deployment (SSH)` workflow transfers this package over SSH. It uses a
protected GitHub `production` environment, serializes deployments, and can run
manually or after a GitHub Release is published. Automatic release deployments
remain disabled until the server, DNS, and environment secrets are configured.

This fallback stays disabled unless `SSH_PRODUCTION_ENABLED=true` is set. See
[`infra/production/README.md`](../infra/production/README.md) for the server
contract and setup instructions.
