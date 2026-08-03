#!/usr/bin/env bash
set -Eeuo pipefail

script_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
coolify_directory="$(cd -- "${script_directory}/.." && pwd)"
test_root="$(mktemp -d "${TMPDIR:-/tmp}/sentinelops-coolify.XXXXXX")"
trap 'rm -rf "${test_root}"' EXIT

export PATH="${script_directory}/fixtures:${PATH}"
export FAKE_COOLIFY_STATE="${test_root}/state.json"
export FAKE_CURL_LOG="${test_root}/curl.log"
export COOLIFY_API_URL=https://coolify.example.com
export COOLIFY_API_TOKEN=never-log-this-token
export COOLIFY_RESOURCE_UUID=sentinelops-resource
export COOLIFY_DEPLOY_TIMEOUT_SECONDS=10
export COOLIFY_DEPLOY_POLL_SECONDS=0
export PRODUCTION_URL=https://sentinelops.example.com

old_digest="$(printf '0%.0s' {1..64})"
api_digest="$(printf 'a%.0s' {1..64})"
web_digest="$(printf 'b%.0s' {1..64})"
next_api_digest="$(printf 'c%.0s' {1..64})"
next_web_digest="$(printf 'd%.0s' {1..64})"
old_api_image="ghcr.io/vahidashtari/sentinelops-api:v9.8.6@sha256:${old_digest}"
old_web_image="ghcr.io/vahidashtari/sentinelops-web:v9.8.6@sha256:${old_digest}"

jq -cn \
  --arg api_image "${old_api_image}" \
  --arg web_image "${old_web_image}" \
  '{API_IMAGE: $api_image, WEB_IMAGE: $web_image, deployments: 0}' \
  >"${FAKE_COOLIFY_STATE}"

export API_IMAGE="ghcr.io/vahidashtari/sentinelops-api:v9.8.7@sha256:${api_digest}"
export WEB_IMAGE="ghcr.io/vahidashtari/sentinelops-web:v9.8.7@sha256:${web_digest}"
export FAKE_HEALTH_VERSION=9.8.7
"${coolify_directory}/deploy.sh" v9.8.7 >/dev/null

[[ "$(jq -r '.API_IMAGE' "${FAKE_COOLIFY_STATE}")" == "${API_IMAGE}" ]]
[[ "$(jq -r '.WEB_IMAGE' "${FAKE_COOLIFY_STATE}")" == "${WEB_IMAGE}" ]]
[[ "$(jq -r '.deployments' "${FAKE_COOLIFY_STATE}")" == 1 ]]
if grep -Fq "${COOLIFY_API_TOKEN}" "${FAKE_CURL_LOG}"; then
  echo "Coolify deploy smoke test: API token was written to the request log" >&2
  exit 1
fi

stable_api_image="${API_IMAGE}"
stable_web_image="${WEB_IMAGE}"
export API_IMAGE="ghcr.io/vahidashtari/sentinelops-api:v9.8.8@sha256:${next_api_digest}"
export WEB_IMAGE="ghcr.io/vahidashtari/sentinelops-web:v9.8.8@sha256:${next_web_digest}"
export FAKE_HEALTH_VERSION=0.0.0
if "${coolify_directory}/deploy.sh" v9.8.8 >/dev/null 2>&1; then
  echo "Coolify deploy smoke test: unhealthy release unexpectedly succeeded" >&2
  exit 1
fi

[[ "$(jq -r '.API_IMAGE' "${FAKE_COOLIFY_STATE}")" == "${stable_api_image}" ]]
[[ "$(jq -r '.WEB_IMAGE' "${FAKE_COOLIFY_STATE}")" == "${stable_web_image}" ]]
[[ "$(jq -r '.deployments' "${FAKE_COOLIFY_STATE}")" == 3 ]]

echo "Coolify deploy smoke test: immutable rollout, health verification, and rollback passed"
