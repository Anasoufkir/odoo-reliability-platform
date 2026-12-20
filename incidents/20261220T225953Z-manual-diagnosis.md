# Incident diagnosis: manual diagnosis

| Field | Value |
| --- | --- |
| Window | 2026-12-20T22:49:53.963500+00:00 to 2026-12-20T22:59:53.963500+00:00 |
| Environment | local |
| Category | lock_contention |
| Confidence | high |
| Engine | rules |
| Diagnosis time | 0.3 s |
| Alerts | none |

## Probable cause

A long transaction holds a row or table lock; ERP workers wait on it and requests time out.

## Evidence (real log lines)

- **L003**: matches the lock_contention signature

  ```text
  2026-12-20 22:58:43.249 UTC [120] odoo@erp app=odoo-1 LOG:  process 120 still waiting for AccessShareLock on relation 16510 of database 16384 after 1000.501 ms at character 30
  ```

## PID correlation

- Odoo worker 1 -> PostgreSQL backend(s) 117, 120 -> blocked by 459 (chaos-lock)

PIDs in the failure chain: 1, 459

## Recommended actions (not executed, human decision required)

1. Identify the blocking backend and its query (risk: low)

    ```bash
    sudo -u postgres psql -d erp -c "SELECT pid, application_name, state, now()-xact_start AS age, left(query,120) FROM pg_stat_activity WHERE pid = ANY(pg_blocking_pids(<waiting pid>))"
    ```

2. If the blocker is not a legitimate job, end it (risk: medium)

    ```bash
    sudo -u postgres psql -c "SELECT pg_terminate_backend(<blocking pid>)"
    ```


## Guardrail notes

- metric: pg_stat_activity shows backends waiting on Lock
