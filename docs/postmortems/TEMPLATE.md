# Post-mortem: <title>

- **Date:** YYYY-MM-DD
- **Authors:**
- **Status:** draft / reviewed
- **Severity:** SEV1 / SEV2 / SEV3

Blameless: the goal is to improve the system, not to find a culprit.

## Summary

Two or three sentences: what happened, impact, how it was fixed.

## Impact

- Duration of user impact:
- Requests in error / error budget consumed (from the SLO dashboard):
- Data loss: yes / no

## Timeline (UTC)

| Time | Event | Source |
|---|---|---|
| | first symptom | Grafana / Loki |
| | alert fired | Alertmanager |
| | AIOps diagnosis received | `incidents/` |
| | mitigation | |
| | back to normal | |

## Root cause

Quote the log lines that prove it (Loki query and lines).

## Detection

How was it detected? Time from start to alert, from alert to diagnosis.

## Resolution

## What went well / what went badly / where we were lucky

## Actions

| Action | Type (prevent / detect / mitigate) | Owner | Due | Ticket |
|---|---|---|---|---|
