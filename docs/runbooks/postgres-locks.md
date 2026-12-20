# Runbook: PostgresLongActiveQuery / PostgresIdleInTransaction

- **Severity:** ticket
- **Fires when:** A query has been active for more than 5 minutes, or a session is idle in transaction.

## Impact

Sessions waiting behind a lock; Odoo workers hang, latency rises.

## Diagnose

```bash
sudo -u postgres psql -d erp -c "SELECT pid, application_name, state, wait_event_type, now()-xact_start AS xact_age, left(query,100) FROM pg_stat_activity WHERE state <> 'idle' ORDER BY xact_age DESC NULLS LAST LIMIT 20;"
sudo -u postgres psql -d erp -c "SELECT pid, pg_blocking_pids(pid) AS blocked_by, left(query,80) FROM pg_stat_activity WHERE cardinality(pg_blocking_pids(pid)) > 0;"
sudo grep "still waiting" /var/log/postgresql/postgresql-16-main.log | tail -20
```
`application_name = odoo-<pid>` maps a backend to an Odoo worker; the same PID is in the Odoo log lines (Loki label `pid`).

## Fix

- Identify the blocking session and its owner before acting.
- Cancel first: `SELECT pg_cancel_backend(<pid>);` then, only if needed, `SELECT pg_terminate_backend(<pid>);`.

## Notes

Chaos scenario `lock` reproduces this incident; the AIOps correlation pairs the waiting and holding PIDs.

---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
