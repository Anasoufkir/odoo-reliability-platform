# Chart `erp` (K8-03)

Odoo Deployment (startup/liveness on `/web/health`, readiness on `/ops/ready`),
Service, Traefik Ingress with cert-manager TLS, filestore PVC, HPA (CPU and
memory), PostgreSQL 16 StatefulSet, and a sync hook Job that installs or
updates modules before each rollout.

Secrets (K8-05) are not in the chart: `erp-odoo-conf` (key `odoo.conf`) and
`erp-db` (key `POSTGRES_PASSWORD`) are SealedSecrets in `k8s/secrets/demo/`,
produced by `scripts/seal-secrets.sh`.

```bash
helm lint k8s/charts/erp -f k8s/charts/erp/values-demo.yaml
helm template erp k8s/charts/erp -f k8s/charts/erp/values-demo.yaml
```
