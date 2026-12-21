#!/usr/bin/env bash
# Scenario "disk-full": the filesystem holding the PostgreSQL data fills up
# (runaway log or export file) until only a small margin is left.
# The margin is free for every user, not only root: on a VPS shared with
# other services, or a filesystem without an ext4 root reserve (XFS, or
# reserve set to 0), filling to the last block would break everything,
# this script included. HostDiskAlmostFull (< 10 % free) and the AIOps
# disk hint (< 5 % free) still trigger with the default 3 % margin.
# Expected diagnosis: disk_full.

SCENARIO="disk-full"
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

PG_DATA="${PG_DATA:-/var/lib/postgresql}"
FILL_DIR="${PG_DATA}/chaos-fill"
FILL_FILE="${FILL_DIR}/fill.bin"
KEEP_PERCENT="${CHAOS_DISK_KEEP_PERCENT:-3}"
KEEP_MIN_MB="${CHAOS_DISK_KEEP_MIN_MB:-1024}"

scenario_start() {
  [[ -d "${PG_DATA}" ]] || die "${PG_DATA} not found"
  install -d -o postgres -g postgres -m 0700 "${FILL_DIR}"
  local block total avail keep fill
  read -r block total avail < <(stat -f -c '%S %b %a' "${FILL_DIR}")
  keep=$((total * block * KEEP_PERCENT / 100))
  ((keep >= KEEP_MIN_MB * 1024 * 1024)) || keep=$((KEEP_MIN_MB * 1024 * 1024))
  fill=$((avail * block - keep))
  ((fill > 0)) || die "only $((avail * block / 1048576)) MiB available, less than the $((keep / 1048576)) MiB margin"
  log "filling ${PG_DATA}: $((fill / 1048576)) MiB, leaving $((keep / 1048576)) MiB free"
  runuser -u postgres -- fallocate -l "${fill}" "${FILL_FILE}" \
    || runuser -u postgres -- dd if=/dev/zero of="${FILL_FILE}" bs=1M count="$((fill / 1048576))" status=none \
    || die "could not write the filler"
  log "filler written: $(du -h "${FILL_FILE}" | cut -f1), $(df -h --output=avail "${PG_DATA}" | tail -1 | tr -d ' ') left"
  for _ in $(seq 1 10); do
    curl -s -o /dev/null --max-time 10 "$(erp_url)/web/login" || true
  done
}

# Removing the file first frees the disk even if PostgreSQL is down;
# chaos_fill only exists after a run of an older version of this script.
scenario_stop() {
  rm -rf "${FILL_DIR}"
  psql_admin -c "DROP TABLE IF EXISTS chaos_fill;" >/dev/null 2>&1 || true
  log "filler removed, $(df -h --output=avail "${PG_DATA}" | tail -1 | tr -d ' ') available"
}

scenario_status() {
  df -h "${PG_DATA}"
}

dispatch "$@"
