#!/usr/bin/env bash
# Local versions of the chaos scenarios (AI-07) for the Docker demo stack.
# The VPS versions live in chaos/ (disk-full and cert-expired need the VPS).
# Usage: local/chaos.sh lock|connections|module-error start|stop

set -euo pipefail

cd "$(dirname "$0")"
SCENARIO="${1:?usage: $0 lock|connections|module-error start|stop}"
ACTION="${2:-start}"
STATE_DIR="../incidents/.local-chaos"
COMPOSE=(docker compose -f compose.yml)
ERP_URL="http://127.0.0.1:8069"
MODULE="chaos_broken_module"

psql_db() {
  "${COMPOSE[@]}" exec -T db psql -X -q -U odoo -d erp "$@"
}

mark() {
  mkdir -p "${STATE_DIR}"
  date +%s >"${STATE_DIR}/${SCENARIO}.started"
  echo "${SCENARIO} started at $(date -u +%H:%M:%SZ)"
}

load() {
  local path="$1" count="$2"
  for _ in $(seq 1 "${count}"); do
    curl -s -o /dev/null --max-time 20 "${ERP_URL}${path}" &
    sleep 0.5
  done
  wait || true
}

case "${SCENARIO}:${ACTION}" in
  lock:start)
    "${COMPOSE[@]}" exec -T -d -e PGAPPNAME=chaos-lock db psql -X -q -U odoo -d erp -c \
      "BEGIN; LOCK TABLE res_users IN ACCESS EXCLUSIVE MODE; SELECT pg_sleep(300); COMMIT;"
    sleep 2
    mark
    load /web/login 10
    ;;
  lock:stop)
    psql_db -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name = 'chaos-lock';"
    ;;
  connections:start)
    for _ in $(seq 1 45); do
      "${COMPOSE[@]}" exec -T -d -e PGAPPNAME=chaos-connections db sh -c "sleep 600 | psql -X -q -U odoo -d erp" || true
    done
    sleep 3
    mark
    load /web/login 10
    ;;
  connections:stop)
    "${COMPOSE[@]}" exec -T db sh -c "pkill -f '[s]leep 600' || true"
    psql_db -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name = 'chaos-connections';" || true
    ;;
  module-error:start)
    "${COMPOSE[@]}" cp "../chaos/addons/${MODULE}" "erp:/mnt/extra-addons/${MODULE}"
    "${COMPOSE[@]}" exec -T -u root erp chown -R odoo:odoo "/mnt/extra-addons/${MODULE}"
    "${COMPOSE[@]}" exec -T erp odoo --db_host=db --db_user=odoo --db_password=odoo -d erp \
      -i "${MODULE}" --stop-after-init --no-http --log-level=warn
    "${COMPOSE[@]}" restart erp
    until curl -sf -o /dev/null "${ERP_URL}/web/health"; do sleep 2; done
    mark
    load /chaos/partner-score 20
    ;;
  module-error:stop)
    "${COMPOSE[@]}" exec -T erp odoo shell --db_host=db --db_user=odoo --db_password=odoo -d erp \
      --no-http --log-level=warn <<'PY'
module = env["ir.module.module"].search([("name", "=", "chaos_broken_module"), ("state", "=", "installed")])
if module:
    module.button_immediate_uninstall()
env.cr.commit()
PY
    "${COMPOSE[@]}" exec -T -u root erp rm -rf "/mnt/extra-addons/${MODULE}"
    "${COMPOSE[@]}" restart erp
    ;;
  *)
    echo "unknown: ${SCENARIO} ${ACTION} (local scenarios: lock, connections, module-error)" >&2
    exit 2
    ;;
esac
if [[ "${ACTION}" == "stop" ]]; then
  rm -f "${STATE_DIR}/${SCENARIO}.started"
  echo "${SCENARIO} stopped"
fi
