# ADR-007: Grafana Alloy instead of Promtail

- **Status:** accepted
- **Requirements:** OB-02

## Context

Promtail reached end of life on 2026-03-02 and receives no more fixes.

## Decision

Grafana Alloy collects the Nginx, PostgreSQL and Odoo logs, adds the `service`, `env` and `pid` labels, and derives the SLI metrics from the Nginx JSON log (`stage.metrics`).

## Consequences

One agent instead of Promtail plus a log exporter. The configuration language changes (River/Alloy syntax).
