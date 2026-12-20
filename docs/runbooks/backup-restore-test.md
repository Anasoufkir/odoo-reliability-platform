# Runbook: RestoreTestFailed / BackupRestoreTestStale

- **Severity:** page / ticket
- **Fires when:** The weekly restore test in a disposable container failed, or has not succeeded for 8 days.

## Impact

A backup that was never restored is not a backup (BK-02).

## Diagnose

```bash
sudo journalctl -u erp-restore-test.service -n 100
cat /var/lib/node_exporter/textfile/erp_restore_test.prom
sudo /usr/local/sbin/erp-restore-test
```

## Fix

- Checksum mismatch: the dump is corrupt; run a new backup and test it.
- `pg_restore` error: compare PostgreSQL client and server versions.


---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
