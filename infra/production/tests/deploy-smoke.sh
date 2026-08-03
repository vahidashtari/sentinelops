#!/usr/bin/env bash
set -Eeuo pipefail

script_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
production_directory="$(cd -- "${script_directory}/.." && pwd)"
test_root="$(mktemp -d "${TMPDIR:-/tmp}/sentinelops-deploy.XXXXXX")"
trap 'rm -rf "${test_root}"' EXIT

export PATH="${script_directory}/fixtures:${PATH}"
export DOCKER_LOG="${test_root}/docker.log"

SITE_ADDRESS=https://sentinelops.example.com \
ACME_EMAIL=operator@example.com \
SENTINELOPS_ROOT="${test_root}" \
SENTINELOPS_OWNER="$(id -un)" \
  "${production_directory}/bootstrap.sh" >/dev/null

export FAKE_HEALTH_VERSION=9.8.7
SENTINELOPS_ROOT="${test_root}" \
  "${production_directory}/deploy.sh" v9.8.7 >/dev/null

# shellcheck disable=SC1091
source "${test_root}/shared/deployment.env"
[[ "${DEPLOYED_VERSION}" == v9.8.7 ]]
[[ "${DEPLOYED_API_IMAGE}" == *sentinelops-api:v9.8.7@sha256:api-v9.8.7 ]]
[[ "${DEPLOYED_WEB_IMAGE}" == *sentinelops-web:v9.8.7@sha256:web-v9.8.7 ]]
[[ -L "${test_root}/current" ]]
grep -Fq "run --rm --no-deps api alembic upgrade head" "${DOCKER_LOG}"

: >"${DOCKER_LOG}"
export FAKE_HEALTH_VERSION=0.0.0
if SENTINELOPS_ROOT="${test_root}" \
  "${production_directory}/deploy.sh" v9.8.8 >/dev/null 2>&1; then
  echo "deploy smoke test: unhealthy release unexpectedly succeeded" >&2
  exit 1
fi

# shellcheck disable=SC1091
source "${test_root}/shared/deployment.env"
[[ "${DEPLOYED_VERSION}" == v9.8.7 ]]
grep -Fq "API_IMAGE=ghcr.io/vahidashtari/sentinelops-api:v9.8.7@sha256:api-v9.8.7" \
  "${DOCKER_LOG}"

echo "deploy smoke test: migration, health verification, and rollback passed"
