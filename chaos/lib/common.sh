#!/usr/bin/env bash
# Shared helpers for the chaos scenarios (AI-07).
# Every scenario: <name>.sh start|stop|status, idempotent, auto-stopped
# after CHAOS_MAX_DURATION by a transient systemd timer.

set -euo pipefail

CHAOS_STATE_DIR="${CHAOS_STATE_DIR:-/var/lib/erp-chaos}"
CHAOS_MAX_DURATION="${CHAOS_MAX_DURATION:-15min}"
CHAOS_LOG="${CHAOS_LOG:-/var/log/erp-chaos.log}"
ERP_DB="${ERP_DB:-erp}"
ERP_CONTAINER="${ERP_CONTAINER:-erp}"
CHAOS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

log() {
  local message
  message="$(date -u +%Y-%m-%dT%H:%M:%SZ) chaos[${SCENARIO}] $*"
  echo "${message}"
  # Never let a full disk turn a log line into a failed start or stop.
  echo "${message}" >>"${CHAOS_LOG}" 2>/dev/null || true
}

die() {
  log "ERROR: $*"
  exit 1
}

require_root() {
  [[ ${EUID} -eq 0 ]] || die "must run as root"
}

is_started() {
  [[ -f "${CHAOS_STATE_DIR}/${SCENARIO}.started" ]]
}

mark_started() {
  install -d -m 0755 "${CHAOS_STATE_DIR}"
  date +%s.%N >"${CHAOS_STATE_DIR}/${SCENARIO}.started"
  local unit="erp-chaos-autostop-${SCENARIO}"
  systemctl stop "${unit}.timer" >/dev/null 2>&1 || true
  systemd-run --quiet --unit "${unit}" --on-active="${CHAOS_MAX_DURATION}" \
    "${CHAOS_DIR}/${SCENARIO}.sh" stop
  log "started, auto-stop in ${CHAOS_MAX_DURATION}"
}

mark_stopped() {
  if is_started; then
    local started now
    started="$(cat "${CHAOS_STATE_DIR}/${SCENARIO}.started")"
    now="$(date +%s.%N)"
    log "stopped after $(awk -v a="${started}" -v b="${now}" 'BEGIN { printf "%.0f", b - a }') s"
    mv "${CHAOS_STATE_DIR}/${SCENARIO}.started" "${CHAOS_STATE_DIR}/${SCENARIO}.last"
  fi
  systemctl stop "erp-chaos-autostop-${SCENARIO}.timer" >/dev/null 2>&1 || true
}

status_line() {
  if is_started; then
    echo "${SCENARIO}: running since $(date -u -d "@$(cut -d. -f1 "${CHAOS_STATE_DIR}/${SCENARIO}.started")" +%H:%M:%SZ)"
  else
    echo "${SCENARIO}: not running"
  fi
}

psql_admin() {
  runuser -u postgres -- psql -X -v ON_ERROR_STOP=1 -At -d "${ERP_DB}" "$@"
}

erp_url() {
  echo "https://${ERP_FQDN:?ERP_FQDN is required (exported by chaos.yml)}"
}

# Background traffic for the whole scenario. Alerts with a "for" clause
# (ErpErrorLogsSpike 5m, ErpLatencyP95High 10m) need a symptom that lasts,
# not a burst of a few seconds. setsid puts the loop in its own process
# group, which outlives the Ansible task and is killed as a whole on stop.
start_load() {
  local path="$1" interval="$2" max_time="$3"
  install -d -m 0755 "${CHAOS_STATE_DIR}"
  # shellcheck disable=SC2016 # expanded by the inner shell
  setsid bash -c 'while :; do curl -s -o /dev/null --max-time "$3" "$1" & sleep "$2"; done' _ \
    "$(erp_url)${path}" "${interval}" "${max_time}" >/dev/null 2>&1 &
  echo $! >"${CHAOS_STATE_DIR}/${SCENARIO}.load.pid"
  log "background load: GET ${path} every ${interval} s until stop"
}

stop_load() {
  local pid_file="${CHAOS_STATE_DIR}/${SCENARIO}.load.pid"
  if [[ -f "${pid_file}" ]]; then
    kill -- "-$(cat "${pid_file}")" 2>/dev/null || true
    rm -f "${pid_file}"
  fi
}

dispatch() {
  require_root
  case "${1:-}" in
    start)
      if is_started; then
        log "already running"
        exit 0
      fi
      scenario_start
      mark_started
      ;;
    stop)
      stop_load
      scenario_stop
      mark_stopped
      ;;
    status)
      status_line
      scenario_status
      ;;
    *)
      echo "usage: $0 start|stop|status" >&2
      exit 2
      ;;
  esac
}
