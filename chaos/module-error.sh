#!/usr/bin/env bash
# Scenario "module-error": a broken custom module is deployed. A computed
# field raises KeyError on every read, so the pages using it return HTTP 500
# and Odoo logs a Traceback with the worker PID.
# Expected diagnosis: application_error.

SCENARIO="module-error"
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

MODULE="chaos_broken_module"
ODOO_CONF="/etc/odoo/odoo.conf"
ADDON_PATH="/mnt/extra-addons/${MODULE}"
LOAD_REQUESTS="${LOAD_REQUESTS:-30}"

odoo_shell() {
  docker exec -i "${ERP_CONTAINER}" odoo shell -c "${ODOO_CONF}" -d "${ERP_DB}" --no-http --log-level=warn
}

# The ERP container drops every capability, so root inside it cannot chown
# and cannot write into /mnt/extra-addons (owned by odoo). The module is
# therefore unpacked by the odoo user itself.
copy_addon() {
  tar -C "${CHAOS_DIR}/addons" --no-same-owner -cf - "${MODULE}" |
    docker exec -i -u odoo "${ERP_CONTAINER}" tar -xf - --no-same-owner -C /mnt/extra-addons
}

# The module lives in the container layer (no bind mount), so the host
# cannot remove it directly. Files left by an older version of this script
# (docker cp) keep the uid of the synced sources and nobody inside the
# capability-less container may delete them: only this cleanup exec gets
# the capabilities back, for one rm, never the ERP process itself.
remove_addon() {
  docker exec --privileged -u root "${ERP_CONTAINER}" rm -rf "${ADDON_PATH}"
}

scenario_start() {
  remove_addon
  copy_addon
  docker exec "${ERP_CONTAINER}" odoo -c "${ODOO_CONF}" -d "${ERP_DB}" -i "${MODULE}" \
    --stop-after-init --no-http --log-level=warn
  docker restart "${ERP_CONTAINER}" >/dev/null
  for _ in $(seq 1 30); do
    curl -sf -o /dev/null --max-time 5 "$(erp_url)/web/health" && break
    sleep 2
  done
  log "${MODULE} installed, Odoo restarted"
  for _ in $(seq 1 "${LOAD_REQUESTS}"); do
    curl -s -o /dev/null --max-time 10 "$(erp_url)/chaos/partner-score" || true
    sleep 1
  done
  log "${LOAD_REQUESTS} requests sent to /chaos/partner-score"
}

scenario_stop() {
  if docker exec "${ERP_CONTAINER}" test -d "${ADDON_PATH}"; then
    odoo_shell <<'PY' || true
module = env["ir.module.module"].search([("name", "=", "chaos_broken_module"), ("state", "=", "installed")])
if module:
    module.button_immediate_uninstall()
env.cr.commit()
PY
    remove_addon
    docker restart "${ERP_CONTAINER}" >/dev/null
    log "${MODULE} uninstalled and removed, Odoo restarted"
  fi
}

scenario_status() {
  docker exec "${ERP_CONTAINER}" test -d "${ADDON_PATH}" && echo "${MODULE} present in the container" || true
}

dispatch "$@"
