# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions: [SemVer](https://semver.org/).
One tagged release per milestone (J1 to J6), once its gate is measured.

## [Unreleased]

### Added

- J1: repository layout, Makefile, lint CI, Terraform module `vps-node` (TF-01) with offline tests, `envs/demo-vps`.
- J1/J2: Ansible roles and playbooks `site`, `release`, `rollback`, `restore`, Molecule test of `common`; backups with weekly restore test (BK-01, BK-02).
- J3: Prometheus, Alertmanager, Loki, Grafana, Alloy; SLO rules and burn-rate alerts with promtool tests; dashboards as code (TF-03); runbooks.
- J4: AIOps package (collect, PID correlation, anonymisation, rules engine, LLM with JSON schema and guardrails, budget); 5 chaos scenarios.
- J5: ERP image, Helm chart, k3s role, ArgoCD applications, Sealed Secrets.
- J6: AWS variant (`aws-env`, `eks`, `aws-shared` with OIDC), full GitLab pipeline, GitHub mirror CI, documentation (ADR, SLO, PRA, post-mortem, interview sheets).

Milestone tags (`v0.1.0` for J1 ... `v1.0.0` for J6) are created when the
corresponding acceptance criteria are proven in `docs/acceptance.md`.
