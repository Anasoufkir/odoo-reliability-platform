#!/usr/bin/env bash
# K8-05: build the Kubernetes secrets from the Ansible Vault and seal them
# with the cluster public key. Only the sealed files are written to the
# repository; the plain secrets never touch the disk.
#
# Needs: ansible-vault, kubectl, kubeseal, and a kubeconfig for the k3s cluster
# (or SEALED_SECRETS_CERT pointing at the controller public certificate).

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VAULT_FILE="${VAULT_FILE:-${ROOT}/ansible/inventories/vps/group_vars/all/vault.yml}"
OUT_DIR="${OUT_DIR:-${ROOT}/k8s/secrets/demo}"
CONTROLLER_NAMESPACE="${CONTROLLER_NAMESPACE:-kube-system}"
CONTROLLER_NAME="${CONTROLLER_NAME:-sealed-secrets-controller}"
ERP_NAMESPACE="${ERP_NAMESPACE:-erp}"
DB_HOST="${DB_HOST:-erp-db}"
DB_USER="${DB_USER:-odoo}"

for tool in ansible-vault kubectl kubeseal; do
  command -v "${tool}" >/dev/null || { echo "${tool} is required" >&2; exit 1; }
done
[[ -f "${VAULT_FILE}" ]] || { echo "vault file not found: ${VAULT_FILE}" >&2; exit 1; }

VAULT_CONTENT="$(ansible-vault view "${VAULT_FILE}")"

vault_value() {
  local value
  value="$(awk -v key="$1" -F': ' '$1 == key { sub(/^[^:]*: */, ""); print; exit }' <<<"${VAULT_CONTENT}")"
  value="${value%\"}"
  value="${value#\"}"
  [[ -n "${value}" ]] || { echo "missing ${1} in ${VAULT_FILE}" >&2; exit 1; }
  printf '%s' "${value}"
}

seal_args=(--format yaml --controller-namespace "${CONTROLLER_NAMESPACE}" --controller-name "${CONTROLLER_NAME}")
if [[ -n "${SEALED_SECRETS_CERT:-}" ]]; then
  seal_args+=(--cert "${SEALED_SECRETS_CERT}")
fi

seal() {
  local output="$1"
  shift
  kubectl create secret generic "$@" --dry-run=client -o yaml | kubeseal "${seal_args[@]}" >"${OUT_DIR}/${output}"
  echo "written ${OUT_DIR}/${output}"
}

DB_PASSWORD="$(vault_value vault_erp_db_password)"
ADMIN_PASSWD="$(vault_value vault_erp_admin_passwd)"
GRAFANA_PASSWORD="$(vault_value vault_grafana_admin_password)"

ODOO_CONF="[options]
db_host = ${DB_HOST}
db_port = 5432
db_user = ${DB_USER}
db_password = ${DB_PASSWORD}
db_name = erp
dbfilter = ^erp\$
list_db = False
admin_passwd = ${ADMIN_PASSWD}
proxy_mode = True
addons_path = /mnt/extra-addons
data_dir = /var/lib/odoo
workers = 2
max_cron_threads = 1
logfile =
"

mkdir -p "${OUT_DIR}"
seal erp-odoo-conf.sealed.yaml erp-odoo-conf -n "${ERP_NAMESPACE}" --from-literal="odoo.conf=${ODOO_CONF}"
seal erp-db.sealed.yaml erp-db -n "${ERP_NAMESPACE}" --from-literal="POSTGRES_PASSWORD=${DB_PASSWORD}"
seal grafana-admin.sealed.yaml grafana-admin -n monitoring \
  --from-literal=admin-user=admin --from-literal="admin-password=${GRAFANA_PASSWORD}"
