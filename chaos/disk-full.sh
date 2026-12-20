#!/usr/bin/env bash
# Scenario "disk-full": the filesystem holding the PostgreSQL data fills up
# (runaway log or export file). The filler runs as the postgres user, so it
# can only consume the blocks available to non-root users: the ext4 root
# reserve stays free for sshd, journald and the stop command.
# Expected diagnosis: disk_full ("No space left on device").

SCENARIO="disk-full"
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

PG_DATA="${PG_DATA:-/var/lib/postgresql}"
FILL_DIR="${PG_DATA}/chaos-fill"
FILL_FILE="${FILL_DIR}/fill.bin"

scenario_start() {
  [[ -d "${PG_DATA}" ]] || die "${PG_DATA} not found"
  install -d -o postgres -g postgres -m 0700 "${FILL_DIR}"
  local avail_kb
  avail_kb="$(df --output=avail -k "${FILL_DIR}" | tail -1 | tr -d ' ')"
  log "filesystem of ${PG_DATA}: ${avail_kb} KiB available to non-root users"
  runuser -u postgres -- fallocate -l "$((avail_kb * 1024))" "${FILL_FILE}" 2>/dev/null \
    || runuser -u postgres -- dd if=/dev/zero of="${FILL_FILE}" bs=1M status=none 2>/dev/null \
    || true
  log "filler written: $(du -h "${FILL_FILE}" | cut -f1)"
  psql_admin -c "CREATE TABLE IF NOT EXISTS chaos_fill (payload text);" >/dev/null 2>&1 || true
  psql_admin -c \
    "INSERT INTO chaos_fill SELECT repeat(md5(g::text), 64) FROM generate_series(1, 200000) g;" \
    >/dev/null 2>&1 || log "insert failed as expected (disk full)"
  for _ in $(seq 1 10); do
    curl -s -o /dev/null --max-time 10 "$(erp_url)/web/login" || true
  done
}

scenario_stop() {
  rm -rf "${FILL_DIR}"
  psql_admin -c "DROP TABLE IF EXISTS chaos_fill;" >/dev/null 2>&1 || true
  log "filler removed, $(df -h --output=avail "${PG_DATA}" | tail -1 | tr -d ' ') available"
}

scenario_status() {
  df -h "${PG_DATA}"
}

dispatch "$@"
