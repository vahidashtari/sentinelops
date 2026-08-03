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

## Next deployment phase

Container publishing is provider-independent. The next phase chooses a hosting
target and adds:

1. managed PostgreSQL and Redis connections;
2. secret injection;
3. an Alembic migration job that runs once per release;
4. API, worker, scheduler, and web service rollout;
5. post-deploy health verification;
6. rollback to the previous immutable image digest.
