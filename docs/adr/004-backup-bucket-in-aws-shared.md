# ADR-004: Backup and state buckets live in a permanent `aws-shared` stack

- **Status:** accepted
- **Requirements:** BK-01, TF-07

## Context

The AWS variant is created and destroyed for each demo, but the VPS backups and the Terraform state must survive `make aws-down`.

## Decision

A separate root module `terraform/envs/aws-shared` owns the state bucket, the backup bucket, the backup IAM user and the OIDC roles, with `prevent_destroy`.

## Consequences

`aws-down` leaves no orphan resource of the demo stack and never deletes backups. The shared stack costs a few cents per month (S3 storage, KMS requests).
