#!/usr/bin/env bash
set -Eeuo pipefail

install_root="${SENTINELOPS_ROOT:-/opt/sentinelops}"
owner="${SENTINELOPS_OWNER:-${SUDO_USER:-$(id -un)}}"
group="$(id -gn "${owner}")"
environment_file="${install_root}/shared/production.env"

fail() {
  echo "bootstrap: $*" >&2
  exit 1
}

[[ -n "${SITE_ADDRESS:-}" ]] || fail "SITE_ADDRESS is required"
[[ "${SITE_ADDRESS}" == http://* || "${SITE_ADDRESS}" == https://* ]] || \
  fail "SITE_ADDRESS must begin with http:// or https://"
[[ "${SITE_ADDRESS}" != *[[:space:]]* ]] || fail "SITE_ADDRESS cannot contain whitespace"
[[ -n "${ACME_EMAIL:-}" ]] || fail "ACME_EMAIL is required"
[[ "${ACME_EMAIL}" != *[[:space:]]* ]] || fail "ACME_EMAIL cannot contain whitespace"
command -v docker >/dev/null || fail "Docker is not installed"
docker compose version >/dev/null || fail "Docker Compose is not installed"
command -v openssl >/dev/null || fail "OpenSSL is not installed"
id "${owner}" >/dev/null 2>&1 || fail "deployment owner ${owner} does not exist"

install -d -o "${owner}" -g "${group}" -m 0750 \
  "${install_root}" "${install_root}/releases"
install -d -o "${owner}" -g "${group}" -m 0700 "${install_root}/shared"

if [[ -f "${environment_file}" ]]; then
  echo "bootstrap: keeping existing ${environment_file}"
  exit 0
fi

umask 077
temporary_file="$(mktemp "${install_root}/shared/production.env.XXXXXX")"
trap 'rm -f "${temporary_file}"' EXIT

{
  printf 'SITE_ADDRESS=%s\n' "${SITE_ADDRESS}"
  printf 'ACME_EMAIL=%s\n' "${ACME_EMAIL}"
  printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)"
  printf 'GRAFANA_ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 32)"
} >"${temporary_file}"

chown "${owner}:${group}" "${temporary_file}"
chmod 0600 "${temporary_file}"
mv "${temporary_file}" "${environment_file}"
trap - EXIT

echo "bootstrap: created ${environment_file}"
echo "bootstrap: secrets are server-side and were not written to the repository"
