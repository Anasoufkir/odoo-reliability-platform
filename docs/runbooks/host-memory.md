# Runbook: HostMemoryPressure

- **Severity:** ticket
- **Fires when:** Available memory below 8 % for 5 minutes.

## Impact

OOM killer risk for Odoo or PostgreSQL.

## Diagnose

```bash
free -m
ps aux --sort=-rss | head -15
sudo dmesg -T | grep -i -E "oom|killed process" | tail
```

## Fix

- Odoo workers: lower `workers` or `limit_memory_soft` in `odoo.conf`.
- PostgreSQL: check `shared_buffers` and `work_mem` against the 8 GB of the VPS.


---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
