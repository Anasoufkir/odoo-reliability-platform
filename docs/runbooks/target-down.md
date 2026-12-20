# Runbook: TargetDown

- **Severity:** ticket
- **Fires when:** A Prometheus scrape target has been down for 5 minutes.

## Impact

Blind spot: alerts depending on that exporter cannot fire.

## Diagnose

```bash
curl -s http://127.0.0.1:9090/api/v1/targets | python3 -m json.tool | grep -E '"job"|"health"|lastError'
systemctl status node_exporter postgres_exporter nginx_exporter alloy
```

## Fix

- Restart the exporter, read its journal: `sudo journalctl -u <exporter> -n 50`.


---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
