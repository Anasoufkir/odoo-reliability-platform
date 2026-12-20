#!/usr/bin/env bash
# Scenario "cert-expired": Nginx serves a certificate that expired yesterday
# (failed renewal). Clients and the blackbox probe reject the handshake;
# Nginx logs "SSL_do_handshake() failed ... certificate expired" at info level.
# Expected diagnosis: tls_certificate.

SCENARIO="cert-expired"
# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "$0")/lib/common.sh"

TLS_SNIPPET="/etc/nginx/snippets/erp-tls.conf"
WORK_DIR="${CHAOS_STATE_DIR}/cert-expired"

scenario_start() {
  install -d -m 0700 "${WORK_DIR}"
  cp -p "${TLS_SNIPPET}" "${WORK_DIR}/erp-tls.conf.orig"
  python3 "${CHAOS_DIR}/lib/expired_cert.py" "${ERP_FQDN:?ERP_FQDN is required}" "${WORK_DIR}"
  cat >"${TLS_SNIPPET}" <<SNIPPET
# chaos cert-expired: restored by cert-expired.sh stop or by Ansible
ssl_certificate ${WORK_DIR}/fullchain.pem;
ssl_certificate_key ${WORK_DIR}/privkey.pem;
SNIPPET
  if ! nginx -t >/dev/null 2>&1; then
    cp -p "${WORK_DIR}/erp-tls.conf.orig" "${TLS_SNIPPET}"
    die "nginx -t failed, original snippet restored"
  fi
  systemctl reload nginx
  log "expired certificate served for ${ERP_FQDN}"
  for _ in $(seq 1 10); do
    curl -s -o /dev/null --max-time 10 "$(erp_url)/web/login" || true
  done
}

scenario_stop() {
  if [[ -f "${WORK_DIR}/erp-tls.conf.orig" ]]; then
    cp -p "${WORK_DIR}/erp-tls.conf.orig" "${TLS_SNIPPET}"
    nginx -t >/dev/null && systemctl reload nginx
    log "original certificate restored"
  fi
  rm -rf "${WORK_DIR}"
}

scenario_status() {
  echo | openssl s_client -connect 127.0.0.1:443 -servername "${ERP_FQDN:-localhost}" 2>/dev/null \
    | openssl x509 -noout -enddate || true
}

dispatch "$@"
