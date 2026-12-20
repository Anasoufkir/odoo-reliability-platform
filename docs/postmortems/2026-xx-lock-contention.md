# Post-mortem: login hangs caused by a lock on res_users (simulated incident)

- **Date:** à compléter après l'exercice `make chaos-lock`
- **Status:** draft, to fill from the real run
- **Severity:** SEV2

This post-mortem documents the simulated incident of the `lock` chaos
scenario. The structure is ready; every number and every log line must come
from the real run (Grafana, Loki, `incidents/`, `/var/log/erp-chaos.log`).

## Summary

A maintenance session took an `ACCESS EXCLUSIVE` lock on `res_users` and kept
its transaction open. Every Odoo request that reads users waited behind it;
logins hung until the session was terminated.

## Impact

- Duration of user impact: à mesurer
- Error budget consumed: à mesurer (SLO dashboard)
- Data loss: none expected (the blocking transaction only held a lock)

## Timeline (UTC)

| Time | Event | Source |
|---|---|---|
| à mesurer | `chaos/lock.sh start` | `/var/log/erp-chaos.log` |
| à mesurer | first `still waiting for AccessShareLock` | Loki `{service="postgresql"}` |
| à mesurer | `ErpLatencyP95High` / `PostgresLongActiveQuery` fired | Alertmanager |
| à mesurer | AIOps diagnosis written | `incidents/<file>.md` |
| à mesurer | blocking session terminated | operator |
| à mesurer | latency back under 2 s | SLO dashboard |

## Root cause

Paste the PostgreSQL lines (`LOG: process <pid> still waiting for ...` and
`DETAIL: Process holding the lock: <pid>`) and the matching Odoo lines with
the same worker PID (`application_name = odoo-<pid>`).

## Detection

- Time from start to first alert: à mesurer
- Time from start to AIOps diagnosis (`benchmark.csv`): à mesurer

## Resolution

`SELECT pg_terminate_backend(<blocking pid>);` decided by the operator after
reading the diagnosis (the AIOps module only recommends).

## Actions

| Action | Type | Owner | Due |
|---|---|---|---|
| Set `lock_timeout` for maintenance sessions | prevent | | |
| Alert on lock waits longer than 30 s (`pg_locks` waiting count) | detect | | |
| Runbook [postgres-locks](../runbooks/postgres-locks.md) reviewed after the exercise | mitigate | | |
