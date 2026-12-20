# SLO, error budget and freeze policy (OB-03, OB-04, OB-05)

## Service level indicators

| SLI | Definition | Source |
|---|---|---|
| Availability | share of ERP HTTP requests answered without a 5xx status | Nginx JSON access log, counter `erp_http_requests_total{status_class}` built by Grafana Alloy |
| Latency | share of ERP HTTP requests served in less than 2 s; p95 shown on the dashboard | histogram `erp_http_request_duration_seconds` (Nginx `request_time`) |
| Probe | `/web/health` answers 200 over HTTPS from the blackbox exporter | `probe_success{job="blackbox-http"}` |

Known blind spot: a request that never reaches Nginx (TLS handshake refused,
DNS failure, VPS down) is not in the access log, so the availability SLI does
not see it. The probe and the `ErpDown` alert cover that case. A user-facing
SLI from an external probe (several locations) would close the gap; it is out
of the budget of this project.

## Objective

- **SLO:** 99.9 % availability over a rolling 30-day window.
- **Error budget:** 0.1 % of the requests of the window. With a constant
  traffic, that is about 43 minutes of complete outage per 30 days.
- Recording rules: `observability/prometheus/rules/slo.yml`
  (`erp:sli_availability:ratio30d`, `erp:error_budget:remaining_ratio`,
  `erp:burn_rate:1h`, `erp:burn_rate:6h`).

## Burn-rate alerts (multi-window, multi-burn-rate)

| Alert | Long window | Short window | Burn rate | Budget spent when it fires | Action |
|---|---|---|---|---|---|
| `ErpErrorBudgetFastBurn` | 1 h | 5 min | > 14.4 | 2 % in 1 h | page |
| `ErpErrorBudgetSlowBurn` | 6 h | 30 min | > 6 | 5 % in 6 h | ticket |

The short window makes the alert stop quickly once the incident is fixed.
The thresholds come from the Google SRE workbook, chapter "Alerting on SLOs".

## Freeze policy

| Budget left (30 days) | Policy |
|---|---|
| > 50 % | normal releases |
| 25 % to 50 % | releases allowed, a rollback plan is checked before each release |
| 0 % to 25 % | only fixes and reliability work; every release needs a reviewed MR |
| < 0 % | feature freeze until the budget is positive again; post-mortem mandatory for every incident that consumed more than 20 % |

Exceptions: security fixes are always allowed.

## Measured values

Fill from the SLO dashboard (Grafana, folder SLO). Do not estimate.

| Period | Availability | Budget left | Incidents |
|---|---|---|---|
| à mesurer | | | |
