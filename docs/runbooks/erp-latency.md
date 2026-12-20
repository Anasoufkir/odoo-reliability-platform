# Runbook: ErpLatencyP95High

- **Severity:** ticket
- **Fires when:** p95 of the request duration (Nginx `request_time`) above 2 s for 10 minutes.

## Impact

Slow pages; often lock waits or an expensive report.

## Diagnose

```promql
erp:http_request_duration_seconds:p95_5m
```
```bash
sudo -u postgres psql -d erp -c "SELECT pid, application_name, wait_event_type, state, now()-query_start AS age, left(query,80) FROM pg_stat_activity WHERE state <> 'idle' ORDER BY age DESC LIMIT 15;"
uptime; free -m
```

## Fix

- Many sessions with `wait_event_type = Lock`: see [postgres-locks](postgres-locks.md).
- CPU saturated by Odoo workers: check cron jobs and long reports, adjust `workers` in `odoo.conf`.
- Memory pressure: see [host-memory](host-memory.md).

## Notes

Chaos scenario `lock` reproduces this alert.

---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
