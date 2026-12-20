# ADR-002: Two firewall layers: OVHcloud edge firewall and UFW

- **Status:** accepted
- **Requirements:** TF-01, SE-03

## Context

The OVHcloud Edge Network Firewall is stateless, IPv4 only and limited to 20 rules. Docker published ports bypass UFW.

## Decision

Edge firewall managed by Terraform as a first layer (established TCP, SSH from allowed CIDRs, 80/443, DNS/NTP replies, deny all). UFW managed by Ansible as the reference, including IPv6. No container publishes a port: they listen on 127.0.0.1 or use the host network.

## Consequences

Two places to update when a port changes; `scripts/exposure-report.sh` checks the result from outside (only 22, 80, 443).
