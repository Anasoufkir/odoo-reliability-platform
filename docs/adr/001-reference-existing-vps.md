# ADR-001: Reference an existing OVHcloud VPS by default

- **Status:** accepted
- **Requirements:** TF-01

## Context

The OVHcloud provider can order a VPS (`ovh_vps` resource), but an order is billed monthly and destroying the resource terminates the service.

## Decision

The `vps-node` module reads an existing VPS by default (`order_new_vps = false`). Ordering stays available behind the variable and is protected by `prevent_destroy`.

## Consequences

`terraform destroy` never terminates the demo VPS by accident. A blank-machine rebuild means reinstalling the OS from the console, then `make up`.
