# Runbooks

One runbook per alert (`runbook_url` annotation in `observability/prometheus/rules/`).

| Runbook | Alerts |
|---|---|
| [erp-down](erp-down.md) | ErpDown |
| [erp-error-logs](erp-error-logs.md) | ErpErrorLogsSpike |
| [erp-error-budget-burn](erp-error-budget-burn.md) | ErpErrorBudgetFastBurn / ErpErrorBudgetSlowBurn |
| [erp-latency](erp-latency.md) | ErpLatencyP95High |
| [tls-certificate](tls-certificate.md) | TlsCertificateExpiringSoon / TlsCertificateInvalid |
| [postgres-down](postgres-down.md) | PostgresDown |
| [postgres-connections](postgres-connections.md) | PostgresConnectionsSaturated |
| [postgres-locks](postgres-locks.md) | PostgresLongActiveQuery / PostgresIdleInTransaction |
| [host-disk-full](host-disk-full.md) | HostDiskAlmostFull / HostDiskWillFillIn4Hours |
| [host-memory](host-memory.md) | HostMemoryPressure |
| [target-down](target-down.md) | TargetDown |
| [backup-failed](backup-failed.md) | BackupFailed / BackupTooOld |
| [backup-restore-test](backup-restore-test.md) | RestoreTestFailed / BackupRestoreTestStale |
