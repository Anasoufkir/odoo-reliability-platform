# Architecture

## Overview

```mermaid
flowchart LR
  user([Users]) -->|HTTPS 443| nginx
  subgraph VPS["OVHcloud VPS - Ubuntu 24.04 (4 vCPU / 8 GB)"]
    nginx[Nginx + Let's Encrypt] --> odoo[Odoo 18 container]
    odoo --> pg[(PostgreSQL 16)]
    alloy[Grafana Alloy] -->|logs service/env/pid| loki[(Loki)]
    alloy -->|SLI metrics| prom[Prometheus]
    exporters[node / postgres / nginx / blackbox exporters] --> prom
    prom --> am[Alertmanager]
    am -->|webhook| aiops[AIOps service]
    aiops -->|queries| loki
    aiops -->|queries| prom
    aiops -->|pg_stat_activity| pg
    grafana[Grafana] --> prom
    grafana --> loki
    backup[erp-backup timers] --> pg
    k3s[k3s + ArgoCD - K8s variant]
  end
  aiops -->|anonymised context| llm[[Claude API]]
  aiops -->|report| chat[Slack / email]
  backup -->|age-encrypted dumps| s3[(S3 backups)]
  gitlab[GitLab CI] -->|terraform plan/apply manual| VPS
  gitlab -->|image| registry[(GitLab registry)]
  gitlab -->|tag bump| repo[(Git repo k8s/)]
  repo --> k3s
  gitlab -.->|push mirror| github[(GitHub public)]
  gitlab -->|OIDC| aws[AWS variant: VPC, EC2, RDS, EKS]
```

All services except Nginx listen on 127.0.0.1; only 22, 80 and 443 are open
(edge firewall + UFW). Secrets come from Ansible Vault, GitLab CI masked
variables and Sealed Secrets; none is in the repository.

## Components and requirements

| Brick | Where | Requirements |
|---|---|---|
| Infrastructure | `terraform/modules/{vps-node,aws-env,eks,grafana}`, `terraform/envs/*` | TF-01 to TF-07 |
| Configuration | `ansible/roles/*`, `ansible/playbooks/*` | AN-01 to AN-06 |
| Image | `docker/erp` | K8-01, SE-04 |
| Kubernetes | `k8s/charts/erp`, `k8s/argocd` | K8-02 to K8-06 |
| CI/CD | `.gitlab-ci.yml`, `.github/workflows/ci.yml` | CI-01 to CI-05 |
| Observability | `observability/` | OB-01 to OB-05 |
| AIOps | `aiops/` | AI-01 to AI-08 |
| Chaos | `chaos/` | AI-07 |
| Backups | `ansible/roles/backup` | BK-01 to BK-03 |

## Release flow (AN-03, AN-04)

1. Pull the new image (no downtime).
2. Pre-release dump, rollback point written to `/opt/erp/state/rollback.json`.
3. Maintenance page on, Odoo stopped.
4. `odoo -u all --stop-after-init` with the new image.
5. New container started, smoke test (`/web/health`, login page).
6. Maintenance page off. On any failure: previous tag and pre-release dump restored.
7. Total time and downtime appended to `/var/log/erp-release.log`.

## Deviations from the brief

| Brief | Choice | Reason |
|---|---|---|
| Odoo 17 | Odoo 18 | ADR-003 |
| Promtail (implicit) | Grafana Alloy | ADR-007 |
| S3 + DynamoDB lock | S3 `use_lockfile` | ADR-005 |
| VPS created by Terraform | existing VPS referenced by default | ADR-001 |
| DNS | OVHcloud zone assumed (`manage_dns` to disable) | TF-01 |

## Decisions (ADR)

| ADR | Title | Requirements |
|---|---|---|
| [ADR-001](adr/001-reference-existing-vps.md) | Reference an existing OVHcloud VPS by default | TF-01 |
| [ADR-002](adr/002-two-firewall-layers.md) | Two firewall layers: OVHcloud edge firewall and UFW | TF-01, SE-03 |
| [ADR-003](adr/003-odoo-18.md) | Odoo 18 instead of Odoo 17 | AN-01, K8-01 |
| [ADR-004](adr/004-backup-bucket-in-aws-shared.md) | Backup and state buckets live in a permanent `aws-shared` stack | BK-01, TF-07 |
| [ADR-005](adr/005-s3-native-locking.md) | S3 native state locking instead of DynamoDB | TF-07 |
| [ADR-006](adr/006-odoo-in-docker-on-the-vm.md) | Odoo runs in Docker on the VM, PostgreSQL natively | AN-01, AN-03 |
| [ADR-007](adr/007-alloy-instead-of-promtail.md) | Grafana Alloy instead of Promtail | OB-02 |
| [ADR-008](adr/008-pid-label-in-loki.md) | Worker PID as a Loki label | OB-02, AI-02 |
| [ADR-009](adr/009-aiops-recommends-only.md) | AIOps: recommendations only, rules engine first, LLM with a hard budget | AI-03, AI-05 |
| [ADR-010](adr/010-gitlab-primary-github-mirror.md) | GitLab is the primary forge, GitHub a public mirror | CI-01 to CI-05 |
