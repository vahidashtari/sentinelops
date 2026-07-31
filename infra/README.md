# SentinelOps Infrastructure

Infrastructure is introduced incrementally so every dependency has a clear
purpose.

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

## Redis and scheduled workers

Redis uses the official Redis 7.2 image and is exposed only on host port `6380`
to avoid a common local `6379` conflict. It transports Celery messages; it does
not replace PostgreSQL as the system of record.

Start the complete local background stack:

```bash
docker compose -f infra/compose.yaml up -d --build
```

The stack contains:

- one Redis broker with append-only persistence and a health check
- one non-root Celery worker with concurrency `1`
- one Celery Beat scheduler

Only one Beat scheduler should run for this schedule. Multiple Beat instances
would publish duplicate dispatcher tasks.

Inspect logs:

```bash
docker compose -f infra/compose.yaml logs -f worker scheduler
```

Stop containers without removing PostgreSQL or Redis volumes:

```bash
docker compose -f infra/compose.yaml down
```
