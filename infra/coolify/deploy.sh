#!/usr/bin/env bash
set -Eeuo pipefail

version="${1:-}"
coolify_url="${COOLIFY_API_URL:-}"
api_token="${COOLIFY_API_TOKEN:-}"
resource_uuid="${COOLIFY_RESOURCE_UUID:-}"
production_url="${PRODUCTION_URL:-}"
api_image="${API_IMAGE:-}"
web_image="${WEB_IMAGE:-}"
deployment_timeout="${COOLIFY_DEPLOY_TIMEOUT_SECONDS:-900}"
poll_interval="${COOLIFY_DEPLOY_POLL_SECONDS:-5}"
images_updated=false

fail() {
  echo "coolify deploy: $*" >&2
  exit 1
}

[[ "${version}" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || \
  fail "version must match vMAJOR.MINOR.PATCH"
[[ "${coolify_url}" =~ ^https://[A-Za-z0-9.-]+(:[0-9]+)?/?$ ]] || \
  fail "COOLIFY_API_URL must be an HTTPS origin without /api/v1 or another path"
[[ -n "${api_token}" ]] || fail "COOLIFY_API_TOKEN is required"
[[ -n "${resource_uuid}" ]] || fail "COOLIFY_RESOURCE_UUID is required"
[[ "${production_url}" =~ ^https://[A-Za-z0-9.-]+(:[0-9]+)?/?$ ]] || \
  fail "PRODUCTION_URL must be an HTTPS origin"
[[ "${api_image}" =~ ^ghcr\.io/vahidashtari/sentinelops-api:${version}@sha256:[0-9a-f]{64}$ ]] || \
  fail "API_IMAGE must pin ${version} to a sha256 digest"
[[ "${web_image}" =~ ^ghcr\.io/vahidashtari/sentinelops-web:${version}@sha256:[0-9a-f]{64}$ ]] || \
  fail "WEB_IMAGE must pin ${version} to a sha256 digest"
[[ "${deployment_timeout}" =~ ^[1-9][0-9]*$ ]] || \
  fail "COOLIFY_DEPLOY_TIMEOUT_SECONDS must be a positive integer"
[[ "${poll_interval}" =~ ^[0-9]+$ ]] || \
  fail "COOLIFY_DEPLOY_POLL_SECONDS must be a non-negative integer"
command -v curl >/dev/null || fail "curl is required"
command -v jq >/dev/null || fail "jq is required"

coolify_url="${coolify_url%/}"
production_url="${production_url%/}"

coolify_request() {
  local method="$1"
  local path="$2"
  local data="${3:-}"
  local arguments=(
    --fail
    --silent
    --show-error
    --connect-timeout 10
    --max-time 60
    --request "${method}"
    --header "Authorization: Bearer ${api_token}"
    --header "Accept: application/json"
  )

  if [[ -n "${data}" ]]; then
    arguments+=(
      --header "Content-Type: application/json"
      --data "${data}"
    )
  fi

  curl "${arguments[@]}" "${coolify_url}/api/v1${path}"
}

update_images() {
  local selected_api_image="$1"
  local selected_web_image="$2"
  local payload

  payload="$(
    jq -cn \
      --arg api_image "${selected_api_image}" \
      --arg web_image "${selected_web_image}" \
      '{data: [
        {
          key: "API_IMAGE",
          value: $api_image,
          is_literal: true,
          is_preview: false
        },
        {
          key: "WEB_IMAGE",
          value: $web_image,
          is_literal: true,
          is_preview: false
        }
      ]}'
  )"

  coolify_request \
    PATCH \
    "/applications/${resource_uuid}/envs/bulk" \
    "${payload}" >/dev/null
}

queue_deployment() {
  local response
  local deployment_uuid
  local payload

  payload="$(jq -cn --arg uuid "${resource_uuid}" '{uuid: $uuid}')"
  if ! response="$(coolify_request POST /deploy "${payload}")"; then
    return 1
  fi
  deployment_uuid="$(jq -r '.deployments[0].deployment_uuid // empty' <<<"${response}")"
  if [[ -z "${deployment_uuid}" ]]; then
    echo "coolify deploy: Coolify did not return a deployment UUID" >&2
    return 1
  fi

  printf '%s\n' "${deployment_uuid}"
}

wait_for_deployment() {
  local deployment_uuid="$1"
  local deadline=$((SECONDS + deployment_timeout))
  local response
  local status

  while ((SECONDS < deadline)); do
    if ! response="$(coolify_request GET "/deployments/${deployment_uuid}")"; then
      return 1
    fi
    status="$(jq -r '.status // empty' <<<"${response}")"

    case "${status}" in
      finished | success | successful)
        echo "coolify deploy: deployment ${deployment_uuid} finished"
        return 0
        ;;
      failed | failure | error | cancelled | canceled)
        echo "coolify deploy: deployment ${deployment_uuid} ended with ${status}" >&2
        return 1
        ;;
      queued | in_progress | running | pending | '')
        ;;
      *)
        echo "coolify deploy: deployment ${deployment_uuid} reports ${status}"
        ;;
    esac

    sleep "${poll_interval}"
  done

  echo "coolify deploy: deployment ${deployment_uuid} timed out" >&2
  return 1
}

verify_health() {
  local response
  local expected_version="${version#v}"

  if ! response="$(
    curl \
      --fail \
      --silent \
      --show-error \
      --retry 12 \
      --retry-all-errors \
      --retry-delay 5 \
      --connect-timeout 10 \
      --max-time 15 \
      "${production_url}/api/health"
  )"; then
    return 1
  fi

  jq -e \
    --arg expected_version "${expected_version}" \
    '.status == "ok" and .version == $expected_version' \
    <<<"${response}" >/dev/null
}

echo "coolify deploy: reading active image references"
environment_response="$(
  coolify_request GET "/applications/${resource_uuid}/envs"
)"
previous_api_image="$(
  jq -r \
    '[.[] | select(.key == "API_IMAGE" and .is_preview != true)]
      | last | (.real_value // .value // empty)' \
    <<<"${environment_response}"
)"
previous_web_image="$(
  jq -r \
    '[.[] | select(.key == "WEB_IMAGE" and .is_preview != true)]
      | last | (.real_value // .value // empty)' \
    <<<"${environment_response}"
)"
[[ -n "${previous_api_image}" ]] || \
  fail "API_IMAGE does not exist in the Coolify application"
[[ -n "${previous_web_image}" ]] || \
  fail "WEB_IMAGE does not exist in the Coolify application"

rollback() {
  local exit_code=$?
  local line="${1:-unknown}"
  local rollback_uuid=""

  trap - ERR
  set +e
  echo "coolify deploy: deployment failed near line ${line}" >&2

  if [[ "${images_updated}" == true ]]; then
    echo "coolify deploy: restoring the previous application images" >&2
    if update_images "${previous_api_image}" "${previous_web_image}"; then
      if rollback_uuid="$(queue_deployment)"; then
        if wait_for_deployment "${rollback_uuid}"; then
          echo "coolify deploy: application rollback finished" >&2
        else
          echo "coolify deploy: rollback deployment failed; inspect Coolify immediately" >&2
        fi
      else
        echo "coolify deploy: could not queue the rollback deployment" >&2
      fi
    else
      echo "coolify deploy: could not restore the previous image references" >&2
    fi
  fi

  exit "${exit_code}"
}
trap 'rollback ${LINENO}' ERR

echo "coolify deploy: selecting immutable images for ${version}"
images_updated=true
update_images "${api_image}" "${web_image}"

if ! deployment_uuid="$(queue_deployment)"; then
  echo "coolify deploy: could not queue deployment" >&2
  false
fi
echo "coolify deploy: queued deployment ${deployment_uuid}"
wait_for_deployment "${deployment_uuid}"

echo "coolify deploy: verifying ${production_url}/api/health"
verify_health

trap - ERR
echo "coolify deploy: ${version} is healthy and active"
echo "coolify deploy: API image ${api_image}"
echo "coolify deploy: Web image ${web_image}"
