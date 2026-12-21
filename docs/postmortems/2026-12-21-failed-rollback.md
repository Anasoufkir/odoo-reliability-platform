# Post-mortem: `make rollback` left the ERP down (demo VPS)

- **Date:** 2026-12-21
- **Authors:** Anas Oufkir
- **Status:** reviewed
- **Severity:** SEV2 (demo environment, ERP fully unavailable)

Blameless: the goal is to improve the system, not to find a culprit.

## Summary

During the rollback test of acceptance criterion 4, `make rollback` dropped
the `erp` database, then failed to restore the pre-release dump: `pg_restore`
ran as the `odoo` role and could not create the `pg_stat_statements`
extension. The database stayed almost empty, the ERP container stayed
stopped and `https://erp.anasoufkir.com` answered 503. The restore script was
fixed (extensions created as `postgres` first), installed on the VPS, and the
same rollback then succeeded in 25.5 s.

## Impact

- Duration of user impact: about 4 minutes, from the start of the restore
  (15:56:42) to the successful rollback (16:00:30). A rollback stops the ERP
  anyway; the unplanned part is the time spent with a broken database.
- Requests in error / error budget consumed: not measured (the probe and the
  SLO dashboard were not read during the incident).
- Data loss: none beyond what a rollback discards by design. The pre-release
  dump was intact and was restored completely.

## Timeline (UTC)

| Time | Event | Source |
|---|---|---|
| 15:55:10 | pre-release dump `erp-erp-20261221T155510Z-pre-release-18.0-28.dump` | `/var/backups/erp/` |
| 15:55:40 | release `18.0 -> 18.0-28`, total 32 s, downtime 26 s | `/var/log/erp-release.log` |
| ~15:56:30 | marker table `rollback_proof` created to prove the database rollback | operator |
| 15:56:42 | `make rollback`: maintenance mode, ERP stopped, `erp-restore` starts | `~/rollback.log` |
| 15:56:43 | `erp-restore` fails (rc 1), play stops with `failed=1` | `~/rollback.log` |
| 15:57 | `current_version` still `18.0-28`, `rollback_proof` missing, HTTP 503, container `Exited` | operator checks |
| 15:57 | cause read in `rollback.log` | operator |
| 15:59 | fix `581da24` pushed | git |
| 16:00:30 | `make rollback` succeeds in 25.5 s: version `18.0`, `res_users` = 5, `rollback_proof` gone, HTTP 303 | operator checks |
| 16:12 | second `make ansible-site`: `changed=0` | Ansible recap |
| 16:13 | restore test OK: 15 s, 5 users, 13 modules | `erp-restore-test` |

## Root cause

`erp-restore` drops and recreates the database, then runs
`pg_restore --no-owner --role=odoo` so that Odoo owns every object. The dump
contains the `pg_stat_statements` extension (loaded by the `postgresql` role
for query statistics), and creating an extension needs a superuser:

```
pg_restore: error: could not execute query: ERROR:  permission denied to create extension "pg_stat_statements"
HINT:  Must be superuser to create this extension.
Command was: CREATE EXTENSION IF NOT EXISTS pg_stat_statements WITH SCHEMA public;
```

With `--exit-on-error`, the restore stopped at that entry, near the start of
the list, after the old database had already been dropped.

Why it was not caught earlier: the weekly `erp-restore-test` restores into a
throwaway PostgreSQL container as `postgres`, a superuser, so it never ran the
`--role=odoo` path that `make rollback` and the automatic rollback of
`make release` use.

## Detection

Manual: the operator saw `failed=1` and the 503 within a minute. No alert
notification was received, because the Alertmanager receivers still point to
a placeholder webhook. Whether `ErpDown` fired was not checked.

## Resolution

`erp-restore` now lists the dump, creates each extension as `postgres`, and
removes the `EXTENSION` and `COMMENT ON EXTENSION` entries from the restore
list before running `pg_restore --role=odoo -L <list>`. The failure and the
fix were reproduced with PostgreSQL 16 (tables restored, owned by `odoo`).
The script was copied to `/usr/local/sbin/erp-restore` on the VPS and the
same rollback point was replayed with `make rollback`.

## What went well / what went badly / where we were lucky

- Well: the pre-release dump and its checksum were intact; the rollback point
  (`rollback.json`) could be replayed as is; the marker table proved that the
  database really went back.
- Badly: the restore drops the database before knowing that the restore can
  succeed; the restore test did not use the production restore path; nobody
  was notified.
- Lucky: it happened during a planned test on a demo VPS, with the operator
  watching.

## Actions

| Action | Type (prevent / detect / mitigate) | Owner | Due | Ticket |
|---|---|---|---|---|
| Create extensions as `postgres` before `pg_restore --role` (`581da24`) | prevent | Anas | 2026-12-21 | done |
| Make `erp-restore-test` call `erp-restore` with the same role, so the weekly test covers the rollback path | detect | Anas | | |
| Restore into a temporary database and swap it in only on success, instead of dropping first | mitigate | Anas | | |
| Configure a real Alertmanager receiver (Slack or e-mail) | detect | Anas | | |
| Check that `ErpDown` fires and notifies during the next rollback test | detect | Anas | | |
