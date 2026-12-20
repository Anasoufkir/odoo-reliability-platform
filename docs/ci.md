# CI/CD (CI-01 to CI-05)

## GitLab pipeline (`.gitlab-ci.yml`)

| Stage | Jobs | When |
|---|---|---|
| lint | yamllint, terraform-fmt, terraform-validate (4 envs), tflint, ansible-lint, shellcheck, helm-lint, python-lint, gitleaks, checkov | every MR and the default branch |
| test | terraform-test, promtool, aiops-tests (JUnit + coverage), molecule (manual, MR touching `roles/common`), sonarcloud (when `SONAR_TOKEN` is set) | idem |
| build | build-image: pushes `erp:sha-<short sha>` | idem |
| scan | trivy-image (blocks on unjustified CRITICAL), trivy-fs | idem |
| plan | plan-demo-vps (MR comment + MR widget), plan-demo-aws (OIDC, read-only role) | MR touching `terraform/`, default branch |
| deploy | apply-demo-vps (**manual**), promote-image, gitops-bump, release-vps, aws-up / aws-down (**manual**, auto stop after 4 h) | default branch |
| mirror | github-mirror (checks that GitHub has the commit) | default branch |

## CI/CD variables (Settings > CI/CD > Variables)

All masked. "Protected" means only available on protected branches and tags.

| Variable | Protected | Purpose |
|---|---|---|
| `OVH_RO_APPLICATION_KEY`, `OVH_RO_APPLICATION_SECRET`, `OVH_RO_CONSUMER_KEY` | no | OVHcloud token with **GET rights only**, for `terraform plan` in MR pipelines |
| `OVH_APPLICATION_KEY`, `OVH_APPLICATION_SECRET`, `OVH_CONSUMER_KEY` | yes | read-write token for `apply-demo-vps` |
| `OVH_ENDPOINT` | no | `ovh-eu` |
| `TF_VAR_vps_service_name`, `TF_VAR_ssh_allowed_cidrs` | no | variables of `envs/demo-vps` (no tfvars in Git) |
| `GITLAB_API_TOKEN` | no | project access token (scope `api`, role Reporter) to post the plan as an MR comment |
| `AWS_PLAN_ROLE_ARN`, `AWS_APPLY_ROLE_ARN`, `TF_STATE_BUCKET` | apply role: yes | outputs of `terraform/envs/aws-shared` (`ci_role_arns`, `state_bucket`) |
| `SSH_PRIVATE_KEY` (type file), `SSH_KNOWN_HOSTS` | yes | deploy key of the `deploy` user, for `release-vps` |
| `ANSIBLE_VAULT_PASSWORD_FILE` (type file) | yes | Ansible Vault password |
| `GITOPS_PUSH_TOKEN` | yes | project access token (scope `write_repository`) for the tag bump in `k8s/` |
| `SONAR_TOKEN` | no | SonarCloud analysis token (CI-04) |
| `GITHUB_MIRROR_URL` | no | public URL of the GitHub mirror, read only |

The OVHcloud read-only token is created at
`https://www.ovh.com/auth/api/createToken` with rights `GET /*` only.

## GitHub mirror (CI-05)

1. Create the public repository `Anasoufkir/odoo-reliability-platform` on GitHub.
2. Create a fine-grained GitHub token limited to this repository, permission
   *Contents: read and write*.
3. GitLab: Settings > Repository > Mirroring repositories, URL
   `https://github.com/Anasoufkir/odoo-reliability-platform.git`, direction *Push*,
   username your GitHub login, password the token, *Mirror only protected branches*.
4. GitHub runs `.github/workflows/ci.yml` (no secret, no deployment).

## SonarCloud (CI-04)

Import the GitLab project in SonarCloud, check `sonar.organization` and
`sonar.projectKey` in `sonar-project.properties`, add `SONAR_TOKEN`, and set
the quality gate on new code (coverage >= 80 %, no new bug or vulnerability).
`sonar.qualitygate.wait=true` makes the job fail when the gate fails.
