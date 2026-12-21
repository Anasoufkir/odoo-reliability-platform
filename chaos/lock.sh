#!/usr/bin/env bash
# Scenario "lock": a maintenance session takes an ACCESS EXCLUSIVE lock on
# res_users and sits on it, like a forgotten migration script. Every Odoo
# request that reads res_users waits; log_lock_waits writes
# "still waiting for AccessShareLock" with the waiting backend PIDs.
# Expected diagnosis: lock_contention.

SCENARIO="lock"
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

LOCK_TABLE="${LOCK_TABLE:-res_users}"
LOCK_SECONDS="${LOCK_SECONDS:-600}"
LOAD_REQUESTS="${LOAD_REQUESTS:-20}"
PID_FILE="${CHAOS_STATE_DIR}/lock.pid"

scenario_start() {
  install -d -m 0755 "${CHAOS_STATE_DIR}"
  # setsid: the session must outlive the Ansible task that started it.
  setsid runuser -u postgres -- env PGAPPNAME=chaos-lock psql -X -q -d "${ERP_DB}" -c \
    "BEGIN; LOCK TABLE ${LOCK_TABLE} IN ACCESS EXCLUSIVE MODE; SELECT pg_sleep(${LOCK_SECONDS}); COMMIT;" \
    >/dev/null 2>&1 &
  echo $! >"${PID_FILE}"
  sleep 2
  log "lock held on ${LOCK_TABLE} for at most ${LOCK_SECONDS} s (psql pid $(cat "${PID_FILE}"))"
  for _ in $(seq 1 "${LOAD_REQUESTS}"); do
    curl -s -o /dev/null --max-time 30 "$(erp_url)/web/login" &
    sleep 0.5
  done
  log "${LOAD_REQUESTS} login page requests sent to create waiting Odoo workers"
}

scenario_stop() {
  psql_admin -c \
    "SELECT count(pg_terminate_backend(pid)) FROM pg_stat_activity WHERE application_name = 'chaos-lock';" \
    >/dev/null || true
  if [[ -f "${PID_FILE}" ]]; then
    kill "$(cat "${PID_FILE}")" 2>/dev/null || true
    rm -f "${PID_FILE}"
  fi
  log "lock released"
}

scenario_status() {
  psql_admin -c \
    "SELECT 'waiting backends: ' || count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock';"
}

dispatch "$@"
