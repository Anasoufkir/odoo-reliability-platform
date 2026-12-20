# Disaster recovery plan (BK-03)

Target: full rebuild (Terraform + Ansible + restore) in **less than 2 hours**,
timed and recorded below.

## Scenarios

| Scenario | Recovery |
|---|---|
| VPS lost or reinstalled | reinstall Ubuntu 24.04 from the OVHcloud console, then the procedure below |
| Database corrupted | restore the last verified dump (`make restore FILE=...`) |
| Bad release | `make rollback` (AN-04) |
| Region / provider outage | AWS variant: `make aws-up`, restore from S3 |

## Objectives

- **RPO:** 24 h (daily dump at 02:30, copy to S3 encrypted with age).
- **RTO:** 2 h for a full rebuild.

## Prerequisites (outside the server)

- Git repository (GitLab, mirror on GitHub).
- Ansible Vault password and the age private key, stored offline (password manager).
- OVHcloud API token, GitLab token (`.env`), Terraform state in GitLab.
- Encrypted backups in the S3 bucket of `terraform/envs/aws-shared`.

## Procedure

```bash
git clone https://github.com/Anasoufkir/odoo-reliability-platform.git && cd odoo-reliability-platform
cp .env.example .env
make up
```

```bash
aws s3 ls s3://<backup bucket>/vps/ | tail -3
cd ansible && ansible-playbook playbooks/restore.yml -e restore_s3_name=<name> -e restore_age_identity_file=~/.age/erp.key
```

```bash
curl -s https://erp.anasoufkir.com/web/health
make aiops-diagnose
```

Checks after the restore: login works, number of users and installed modules
match the restore-test metrics, Grafana dashboards are green, backup timer
active (`systemctl list-timers | grep erp`).

## Timing log

Record each real exercise. Do not fill with estimates.

| Date | Scenario | Start | ERP back in HTTPS | Data restored | Total | Problems met |
|---|---|---|---|---|---|---|
| à mesurer | full rebuild | | | | | |
