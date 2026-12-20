# Runbook: ErpErrorBudgetFastBurn / ErpErrorBudgetSlowBurn

- **Severity:** page (fast) / ticket (slow)
- **Fires when:** Multi-window burn rate of the 99.9 % availability SLO: 1 h and 5 min windows above 14.4 (2 % of the 30-day budget in 1 h), or 6 h and 30 min windows above 6.

## Impact

At 14.4x the whole monthly budget is gone in about 2 days; at 6x in 5 days. See [docs/slo.md](../slo.md).

## Diagnose

Open the **SLO** dashboard: SLI, budget left, burn rate per window. Then:
```promql
sum by (status_class) (rate(erp_http_requests_total[5m]))
topk(10, sum by (uri) (rate(erp_http_requests_total{status_class="5xx"}[5m])))
```

## Fix

- Find the symptom alert that fires at the same time (ErpDown, ErpErrorLogsSpike, PostgreSQL) and follow its runbook.
- Fast burn after a release: roll back first, investigate after.
- Budget below 0: apply the freeze policy of [docs/slo.md](../slo.md).

## Notes

Every fast burn deserves a post-mortem ([template](../postmortems/TEMPLATE.md)).

---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
