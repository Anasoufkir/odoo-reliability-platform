# ADR-008: Worker PID as a Loki label

- **Status:** accepted
- **Requirements:** OB-02, AI-02

## Context

The AIOps correlation needs to join Odoo lines and PostgreSQL lines by process. Loki labels must stay low-cardinality.

## Decision

`pid` is a label because the brief requires it and the number of Odoo workers and PostgreSQL backends on one VPS is small (tens). Retention is 7 days.

## Consequences

On a large fleet, the PID would move to structured metadata. Documented trade-off.
