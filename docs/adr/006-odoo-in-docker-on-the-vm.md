# ADR-006: Odoo runs in Docker on the VM, PostgreSQL natively

- **Status:** accepted
- **Requirements:** AN-01, AN-03

## Context

Releases must be fast and reversible; PostgreSQL must keep its data and logs on the host for backups and log correlation.

## Decision

Odoo runs from the same image as Kubernetes (`docker/erp`), started by Ansible (`community.docker`), host network, bound to 127.0.0.1. PostgreSQL 16 from PGDG runs as a system service.

## Consequences

A release is an image tag change plus `-u all`; a rollback is the previous tag plus the pre-release dump. One image is tested for both variants.
