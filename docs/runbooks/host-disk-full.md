# Runbook: HostDiskAlmostFull / HostDiskWillFillIn4Hours

- **Severity:** page / ticket
- **Fires when:** Less than 10 % free, or linear prediction says full within 4 hours.

## Impact

PostgreSQL stops writing (`No space left on device`), backups fail.

## Diagnose

```bash
df -h
sudo du -xh --max-depth=2 /var | sort -h | tail -15
sudo journalctl --disk-usage
sudo docker system df
ls -lh /var/backups/erp | tail
```

## Fix

- Old local backups: retention is 7 days, check that the backup timer runs.
- Docker images: `sudo docker image prune` (keep the current and previous ERP tags for rollback).
- Unknown big file: identify the owner before deleting.

## Notes

Chaos scenario `disk-full` reproduces this alert.

---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
