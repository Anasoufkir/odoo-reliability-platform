# Runbook: BackupFailed / BackupTooOld

- **Severity:** page / ticket
- **Fires when:** Last backup run failed, or no successful daily backup for more than 26 hours.

## Impact

The recovery point objective is no longer met.

## Diagnose

```bash
systemctl list-timers | grep erp-backup
sudo journalctl -u erp-backup.service -n 100
cat /var/lib/node_exporter/textfile/erp_backup.prom
ls -lh /var/backups/erp | tail
```

## Fix

- Fix the cause (disk, S3 credentials, PostgreSQL), then run `make backup` and check the metrics again.
- S3 errors: check the IAM user `erp-vps-backup` key in the Ansible Vault and the bucket policy.


---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
