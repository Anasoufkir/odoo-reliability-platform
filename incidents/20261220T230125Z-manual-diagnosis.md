# Incident diagnosis: manual diagnosis

| Field | Value |
| --- | --- |
| Window | 2026-12-20T22:51:25.897212+00:00 to 2026-12-20T23:01:25.897212+00:00 |
| Environment | local |
| Category | connection_saturation |
| Confidence | medium |
| Engine | rules |
| Diagnosis time | 0.3 s |
| Alerts | none |

## Probable cause

PostgreSQL max_connections is exhausted: new ERP requests cannot get a connection.

## Evidence (real log lines)

- **L005**: matches the connection_saturation signature

  ```text
  2026-12-20 23:01:06.255 UTC [1082] odoo@erp app=[unknown] FATAL:  sorry, too many clients already
  ```

## PID correlation

- none found

## Recommended actions (not executed, human decision required)

1. List connections by application and state (risk: low)

    ```bash
    sudo -u postgres psql -c "SELECT application_name, state, count(*) FROM pg_stat_activity GROUP BY 1,2 ORDER BY 3 DESC"
    ```

2. Terminate the idle connections of the non-ERP client that leaks them (risk: medium)

    ```bash
    sudo -u postgres psql -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name = '<client>' AND state = 'idle'"
    ```


## Collection errors

- postgresql: connection failed: connection to server at "172.18.0.2", port 5432 failed: FATAL:  sorry, too many clients already
