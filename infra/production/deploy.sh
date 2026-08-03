#!/usr/bin/env bash
set -Eeuo pipefail

version="${1:-}"
install_root="${SENTINELOPS_ROOT:-/opt/sentinelops}"
script_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
release_directory="$(cd -- "${script_directory}/.." && pwd)"
compose_file="${script_directory}/compose.yaml"
environment_file="${install_root}/shared/production.env"
state_file="${install_root}/shared/deployment.env"
current_link="${install_root}/current"
rollout_started=false

fail() {
  echo "deploy: $*" >&2
  exit 1
}

[[ "${version}" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || \
  fail "version must match vMAJOR.MINOR.PATCH"
[[ -f "${compose_file}" ]] || fail "missing ${compose_file}"
[[ -f "${environment_file}" ]] || \
  fail "missing ${environment_file}; run bootstrap.sh first"
command -v docker >/dev/null || fail "Docker is not installed"
docker compose version >/dev/null || fail "Docker Compose is not installed"
command -v curl >/dev/null || fail "curl is not installed"
command -v realpath >/dev/null || fail "realpath is not installed"

set -a
# shellcheck disable=SC1090
source "${environment_file}"
set +a

[[ -n "${SITE_ADDRESS:-}" ]] || fail "SITE_ADDRESS is missing"

previous_version=""
previous_api_image=""
previous_web_image=""
previous_release=""
if [[ -f "${state_file}" ]]; then
  # shellcheck disable=SC1090
  source "${state_file}"
  previous_version="${DEPLOYED_VERSION:-}"
  previous_api_image="${DEPLOYED_API_IMAGE:-}"
  previous_web_image="${DEPLOYED_WEB_IMAGE:-}"
fi
if [[ -L "${current_link}" ]]; then
  previous_release="$(realpath "${current_link}")"
fi

api_tag="ghcr.io/vahidashtari/sentinelops-api:${version}"
web_tag="ghcr.io/vahidashtari/sentinelops-web:${version}"

echo "deploy: resolving immutable images for ${version}"
docker pull "${api_tag}"
docker pull "${web_tag}"
API_IMAGE="$(docker image inspect --format '{{index .RepoDigests 0}}' "${api_tag}")"
WEB_IMAGE="$(docker image inspect --format '{{index .RepoDigests 0}}' "${web_tag}")"
export API_IMAGE WEB_IMAGE

compose=(
  docker compose
  --project-name sentinelops
  --env-file "${environment_file}"
  --file "${compose_file}"
)

rollback() {
  local exit_code="${1:-1}"
  trap - ERR
  set +e

  if [[ "${rollout_started}" != true ]]; then
    echo "deploy: failed before rollout; no running services were changed" >&2
    exit "${exit_code}"
  fi

  if [[ -n "${previous_release}" && -n "${previous_api_image}" && -n "${previous_web_image}" ]]; then
    echo "deploy: health check failed; rolling back to ${previous_version}" >&2
    export API_IMAGE="${previous_api_image}"
    export WEB_IMAGE="${previous_web_image}"
    docker compose \
      --project-name sentinelops \
      --env-file "${environment_file}" \
      --file "${previous_release}/production/compose.yaml" \
      up --detach --remove-orphans --wait --wait-timeout 180
  else
    echo "deploy: first deployment failed; stopping public application services" >&2
    "${compose[@]}" stop gateway web api worker scheduler
  fi

  exit "${exit_code}"
}
trap rollback ERR

"${compose[@]}" config --quiet
"${compose[@]}" pull
"${compose[@]}" up --detach --wait --wait-timeout 120 postgres redis

rollout_started=true
echo "deploy: applying database migrations"
"${compose[@]}" run --rm --no-deps api alembic upgrade head

echo "deploy: rolling out ${version}"
"${compose[@]}" up --detach --remove-orphans --wait --wait-timeout 180

health_url="${SITE_ADDRESS%/}/api/health"
echo "deploy: verifying ${health_url}"
health_response="$(
  curl \
    --fail \
    --silent \
    --show-error \
    --retry 12 \
    --retry-all-errors \
    --retry-delay 5 \
    --max-time 10 \
    "${health_url}"
)"
expected_version="${version#v}"
if ! grep -Fq "\"version\":\"${expected_version}\"" <<<"${health_response}"; then
  echo "deploy: health response does not report version ${expected_version}" >&2
  rollback 1
fi

umask 077
temporary_state="$(mktemp "${install_root}/shared/deployment.env.XXXXXX")"
{
  printf 'DEPLOYED_VERSION=%q\n' "${version}"
  printf 'DEPLOYED_API_IMAGE=%q\n' "${API_IMAGE}"
  printf 'DEPLOYED_WEB_IMAGE=%q\n' "${WEB_IMAGE}"
} >"${temporary_state}"
mv "${temporary_state}" "${state_file}"
ln -sfn "${release_directory}" "${current_link}"

trap - ERR
echo "deploy: ${version} is healthy and active"
echo "deploy: API image ${API_IMAGE}"
echo "deploy: Web image ${WEB_IMAGE}"
