#!/usr/bin/env sh
# CI-01: post a terraform plan as a merge request comment.
# Needs GITLAB_API_TOKEN (project access token, scope api, role Reporter);
# without it the plan stays available as a job artifact and in the MR widget.
# Usage: post-plan-comment.sh <plan.txt> <env name>

set -eu

PLAN_FILE="$1"
ENV_NAME="$2"

if [ -z "${CI_MERGE_REQUEST_IID:-}" ]; then
  echo "not a merge request pipeline, comment skipped"
  exit 0
fi
if [ -z "${GITLAB_API_TOKEN:-}" ]; then
  echo "GITLAB_API_TOKEN not set, comment skipped (plan kept as artifact)"
  exit 0
fi

SUMMARY="$(grep -E '^(Plan:|No changes\.)' "${PLAN_FILE}" | tail -1 || true)"
BODY_FILE="$(mktemp)"
{
  printf '### terraform plan `%s`\n\n' "${ENV_NAME}"
  printf '**%s**\n\n' "${SUMMARY:-see the job log}"
  printf 'Pipeline: %s\n\n' "${CI_PIPELINE_URL}"
  printf '<details><summary>Full plan</summary>\n\n```hcl\n'
  head -c 60000 "${PLAN_FILE}"
  printf '\n```\n\n</details>\n\n'
  printf '`apply` stays manual (CI-03): job `apply-%s` on the default branch.\n' "${ENV_NAME}"
} >"${BODY_FILE}"

curl --silent --show-error --fail \
  --header "PRIVATE-TOKEN: ${GITLAB_API_TOKEN}" \
  --data-urlencode "body@${BODY_FILE}" \
  "${CI_API_V4_URL}/projects/${CI_PROJECT_ID}/merge_requests/${CI_MERGE_REQUEST_IID}/notes" >/dev/null
echo "plan posted on !${CI_MERGE_REQUEST_IID}"
