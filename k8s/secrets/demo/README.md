# Sealed secrets (K8-05)

Only `*.sealed.yaml` files go here: they are encrypted with the cluster's
Sealed Secrets public key and are safe to commit. Generate them with:

```bash
scripts/seal-secrets.sh
```

Expected objects in namespace `erp`: `erp-odoo-conf` (key `odoo.conf`) and
`erp-db` (key `POSTGRES_PASSWORD`). In namespace `monitoring`: `grafana-admin`
(keys `admin-user`, `admin-password`).
