# ADR-010: GitLab is the primary forge, GitHub a public mirror

- **Status:** accepted
- **Requirements:** CI-01 to CI-05

## Context

The brief targets GitLab CI (terraform state, registry, environments) and a public GitHub showcase.

## Decision

GitLab runs the full pipeline and owns the state and the registry. GitHub receives a push mirror and runs a secret-free CI (lint, tests, build, scans) in `.github/workflows/ci.yml`.

## Consequences

Two CI definitions to keep aligned; deployments only run from GitLab.
