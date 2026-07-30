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
