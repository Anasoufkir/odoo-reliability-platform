#!/usr/bin/env bash
# Scenario "connections": a misbehaving client opens idle connections until
# max_connections is reached (connection leak). New Odoo connections fail with
# "sorry, too many clients already" or "remaining connection slots are reserved".
# Expected diagnosis: connection_saturation.

SCENARIO="connections"
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

CHAOS_ROLE="chaos_client"
HOLD_SECONDS="${HOLD_SECONDS:-900}"
PASS_FILE="${CHAOS_STATE_DIR}/connections.pass"
PIDS_FILE="${CHAOS_STATE_DIR}/connections.pids"

scenario_start() {
  install -d -m 0755 "${CHAOS_STATE_DIR}"
  local password max reserved count
  password="$(openssl rand -hex 24)"
  (umask 077 && echo "${password}" >"${PASS_FILE}")
  psql_admin -c "DROP ROLE IF EXISTS ${CHAOS_ROLE};" >/dev/null
  psql_admin -c "CREATE ROLE ${CHAOS_ROLE} LOGIN PASSWORD '${password}';" >/dev/null
  max="$(psql_admin -c 'SHOW max_connections;')"
  reserved="$(psql_admin -c 'SHOW superuser_reserved_connections;')"
  count=$((max - reserved + 5))
  : >"${PIDS_FILE}"
  for _ in $(seq 1 "${count}"); do
    # setsid: the sessions must outlive the Ansible task that started them.
    # shellcheck disable=SC2016 # expanded by the inner shell
    PGPASSWORD="${password}" PGAPPNAME=chaos-connections setsid bash -c \
      'sleep "$1" | psql -X -q -h 127.0.0.1 -U "$2" -d "$3"' _ \
      "${HOLD_SECONDS}" "${CHAOS_ROLE}" "${ERP_DB}" >/dev/null 2>&1 &
    echo $! >>"${PIDS_FILE}"
    sleep 0.05
  done
  log "opened up to ${count} idle connections (max_connections=${max}, reserved=${reserved})"
  for _ in $(seq 1 10); do
    curl -s -o /dev/null --max-time 10 "$(erp_url)/web/login" || true
  done
}

scenario_stop() {
  if [[ -f "${PIDS_FILE}" ]]; then
    xargs -r kill <"${PIDS_FILE}" 2>/dev/null || true
    rm -f "${PIDS_FILE}"
  fi
  pkill -u root -f "sleep ${HOLD_SECONDS}" 2>/dev/null || true
  psql_admin -c \
    "SELECT count(pg_terminate_backend(pid)) FROM pg_stat_activity WHERE usename = '${CHAOS_ROLE}';" \
    >/dev/null || true
  psql_admin -c "DROP ROLE IF EXISTS ${CHAOS_ROLE};" >/dev/null || true
  rm -f "${PASS_FILE}"
  log "connections closed, role ${CHAOS_ROLE} dropped"
}

scenario_status() {
  psql_admin -c \
    "SELECT 'connections: ' || count(*) || ' / ' || current_setting('max_connections') FROM pg_stat_activity;"
}

dispatch "$@"
