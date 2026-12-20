#!/usr/bin/env bash
# SE-03: external exposure report. Run it from OUTSIDE the VPS (laptop or
# CI runner): only 22, 80 and 443 must answer. Writes a Markdown report in
# docs/security/ with the raw nmap output, without interpretation.
#
# Usage: scripts/exposure-report.sh erp.example.com

set -euo pipefail

HOST="${1:?usage: $0 <host>}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${ROOT}/docs/security"
EXPECTED="22/tcp 80/tcp 443/tcp"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
REPORT="${OUT_DIR}/exposure-${STAMP}.md"

command -v nmap >/dev/null || { echo "nmap is required" >&2; exit 1; }
mkdir -p "${OUT_DIR}"

TCP="$(nmap -Pn -sT -p- --open -T4 "${HOST}")"
OPEN="$(awk '/^[0-9]+\/tcp/ && $2 == "open" { print $1 }' <<<"${TCP}" | xargs)"
UNEXPECTED=""
for port in ${OPEN}; do
  [[ " ${EXPECTED} " == *" ${port} "* ]] || UNEXPECTED="${UNEXPECTED} ${port}"
done

TLS="$(nmap -Pn -p 443 --script ssl-enum-ciphers "${HOST}" || true)"

{
  echo "# Exposure report - ${HOST}"
  echo
  echo "- Date (UTC): ${STAMP}"
  echo "- Expected open TCP ports: ${EXPECTED}"
  echo "- Open TCP ports found: ${OPEN:-none}"
  echo "- Unexpected: ${UNEXPECTED:-none}"
  echo
  echo "## nmap -sT -p- --open"
  echo
  echo '```'
  echo "${TCP}"
  echo '```'
  echo
  echo "## TLS (ssl-enum-ciphers on 443)"
  echo
  echo '```'
  echo "${TLS}"
  echo '```'
} >"${REPORT}"

echo "report written: ${REPORT}"
if [[ -n "${UNEXPECTED}" ]]; then
  echo "unexpected open ports:${UNEXPECTED}" >&2
  exit 1
fi
