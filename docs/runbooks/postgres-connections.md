# Runbook: PostgresConnectionsSaturated

- **Severity:** page
- **Fires when:** More than 85 % of `max_connections` used for 2 minutes.

## Impact

New connections fail with `sorry, too many clients already` or `remaining connection slots are reserved`.

## Diagnose

```bash
sudo -u postgres psql -c "SELECT usename, application_name, client_addr, state, count(*) FROM pg_stat_activity GROUP BY 1,2,3,4 ORDER BY 5 DESC;"
```

## Fix

- One client holds most idle sessions (leak): terminate its idle sessions, then fix the client.
```bash
sudo -u postgres psql -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name = '<client>' AND state = 'idle';"
```
- Odoo itself: `workers x db_maxconn` must stay below `max_connections` minus the reserved slots.

## Notes

Chaos scenario `connections` reproduces this alert. Terminating sessions is a manual decision: the AIOps module only recommends it.

---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
