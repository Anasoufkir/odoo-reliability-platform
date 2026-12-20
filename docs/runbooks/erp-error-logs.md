# Runbook: ErpErrorLogsSpike

- **Severity:** page
- **Fires when:** Odoo writes more than 0.1 ERROR/CRITICAL lines per second for 5 minutes (counter derived by Alloy from the container logs).

## Impact

Some pages return HTTP 500. Often a broken module or a bad release.

## Diagnose

```bash
sudo docker logs --since 15m erp 2>&1 | grep -E "ERROR|CRITICAL" | tail -30
cat /opt/erp/state/current_version
tail -n 20 /var/log/erp-release.log
```
In Grafana Explore (Loki): `{service="erp", level=~"ERROR|CRITICAL"}`, group by `pid` to see whether one worker or all workers fail.

## Fix

- Error started right after a release: `make rollback` (AN-04).
- Traceback in a custom module: disable the route or uninstall the module, open a bug with the log lines.
- `psycopg2.errors.*`: the database is the cause, see the PostgreSQL runbooks.

## Notes

Chaos scenario `module-error` reproduces this alert.

---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
