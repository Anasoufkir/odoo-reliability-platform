# Module `aws-env` (TF-02)

Ephemeral AWS variant of the platform: VPC (2 public + 2 private subnets),
minimal security groups, EC2 (Ubuntu 24.04, IMDSv2, encrypted gp3), RDS
PostgreSQL 16 (private, encrypted, password managed by RDS in Secrets
Manager), least-privilege IAM role (SSM + read-only access to the backup bucket).

The S3 backup bucket is **not** in this module: it lives in `envs/aws-shared`
so that it survives `make aws-down` (see ADR-004).

Cost guardrails: no NAT gateway, single-AZ RDS `db.t4g.micro`, flow logs kept 7 days.
Destroy after every demo: `make aws-down`.
