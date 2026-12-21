# Security (SE-01 to SE-05)

| Requirement | Implementation | Check |
|---|---|---|
| SE-01 SSH key only, no root, fail2ban | `common` role: sshd drop-in (`PermitRootLogin no`, `PasswordAuthentication no`), exclusive authorized keys, fail2ban jails sshd + nginx | Molecule `verify.yml` (`sshd -T`) |
| SE-02 TLS everywhere, headers | Let's Encrypt (certbot timer), TLS 1.2/1.3, HSTS, CSP frame-ancestors, nosniff, Referrer-Policy | blackbox `probe_ssl_earliest_cert_expiry`, alert `TlsCertificateExpiringSoon` |
| SE-03 only 22/80/443 | edge firewall (Terraform) + UFW (Ansible), services on 127.0.0.1 | `make exposure-report` (nmap from outside), reports in `docs/security/` |
| SE-04 Trivy, gitleaks | CI jobs `trivy-image`, `trivy-fs`, `gitleaks`; `docker/erp/.trivyignore` with one justification per CVE | pipeline |
| SE-05 least privilege, OIDC | `aws-shared/oidc.tf`: plan role read-only on any ref, apply role limited to `main` (GitLab) or environment `demo-aws` (GitHub); no AWS key in CI | IAM policy simulator, CloudTrail |

## Secrets

- Never in Git: `.env`, `*.tfvars`, `vault.yml` in clear, keys (`.gitignore`), gitleaks in CI.
- Ansible Vault: `ansible/inventories/<env>/group_vars/all/vault.yml` (copy of `ansible/vault.example.yml`, then `ansible-vault encrypt`).
- Kubernetes: Sealed Secrets (`scripts/seal-secrets.sh`), only `*.sealed.yaml` committed.
- Backups: encrypted with age before leaving the server; the private key stays offline.
- LLM key: environment variable on the server (`/etc/aiops/aiops.env`, mode 0640), monthly budget enforced by the AIOps module.
- The only long-lived AWS key is the backup IAM user of the VPS (outside AWS, no OIDC): Put/Get on `vps/*` only, rotated manually, stored in Ansible Vault.

## Checkov skips

Every skipped check is justified in `.checkov.yaml`. Summary: demo RDS
without deletion protection / Multi-AZ, short log retention without CMK,
port 80 for ACME, the VPS backup IAM user, public EKS endpoint restricted by
CIDR, the stale EKS version list of checkov, no access logging or replication
on the two small buckets.

## Supply chain

- Base images and tools pinned by version (Terraform, tflint, Trivy, gitleaks,
  Prometheus, Helm). Pin by digest for a production use.
- No third-party GitHub Action except `actions/checkout` and
  `actions/setup-python` (after the trivy-action tag hijack of March 2026,
  CVE-2026-33634). Pin them by SHA once the repository is public.
