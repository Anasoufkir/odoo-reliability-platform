# Incident diagnosis: manual diagnosis

| Field | Value |
| --- | --- |
| Window | 2026-12-20T23:17:44+00:00 to 2026-12-20T23:18:48.079529+00:00 |
| Environment | local |
| Category | application_error |
| Confidence | medium |
| Engine | rules |
| Diagnosis time | 0.2 s |
| Alerts | none |

## Probable cause

An Odoo module raises an error: requests that load it fail with HTTP 500.

## Evidence (real log lines)

- **L001**: matches the application_error signature

  ```text
  2026-12-20 23:17:54,426 18 ERROR erp odoo.http: Exception during request handling. 
Traceback (most recent call last):
  File "/usr/lib/python3/dist-packages/odoo/http.py", line 2655, in __call__
    response = request._serve_db()
               ^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3/dist-packages/odoo/http.py", line 2181, in _serve_db
    return self._transactioning(
           ^^^^^^^^^^^^
  ```

## PID correlation

- none found

## Recommended actions (not executed, human decision required)

1. Read the full traceback of the worker (risk: low)

    ```bash
    docker logs --since 15m erp 2>&1 | grep -A30 Traceback | head -80
    ```

2. Roll back to the previous release if the error appeared after a deployment (risk: medium)

    ```bash
    make rollback
    ```

