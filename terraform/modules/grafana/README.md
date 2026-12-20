# Module `grafana` (TF-03)

Declares in code the Prometheus, Loki and Alertmanager datasources, the
"Odoo Reliability Platform" and "SLO" folders, every dashboard JSON from
`observability/grafana/dashboards/`, and a Grafana-managed alert on the
weekly restore test (BK-02).

Applied from `terraform/envs/demo-vps-grafana` once Grafana is up (Ansible role `monitoring`).
