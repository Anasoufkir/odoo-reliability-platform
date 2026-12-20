# ADR-005: S3 native state locking instead of DynamoDB

- **Status:** accepted
- **Requirements:** TF-07

## Context

The DynamoDB table for the S3 backend lock is deprecated since Terraform 1.11; S3 conditional writes provide the lock.

## Decision

`use_lockfile = true` in `backend.hcl`, no DynamoDB table.

## Consequences

One less resource and one less IAM permission set. Requires Terraform >= 1.10.
