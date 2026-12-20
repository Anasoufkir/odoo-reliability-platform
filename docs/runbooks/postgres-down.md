# Runbook: PostgresDown

- **Severity:** page
- **Fires when:** postgres_exporter reports `pg_up == 0` for 1 minute.

## Impact

Odoo cannot serve any request that touches the database.

## Diagnose

```bash
sudo systemctl status postgresql@16-main
sudo tail -n 50 /var/log/postgresql/postgresql-16-main.log
df -h /var/lib/postgresql
sudo -u postgres psql -c "SELECT 1;"
```

## Fix

- Disk full: see [host-disk-full](host-disk-full.md), then start the service.
- Crash: read the log before restarting; `sudo systemctl start postgresql@16-main`.
- Data corruption: stop, follow [docs/pra.md](../pra.md) (restore from the last verified backup).


---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
