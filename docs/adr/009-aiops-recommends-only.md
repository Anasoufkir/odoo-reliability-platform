# ADR-009: AIOps: recommendations only, rules engine first, LLM with a hard budget

- **Status:** accepted
- **Requirements:** AI-03, AI-05

## Context

The diagnosis must cite real log lines, never act on its own, and cost less than 5 EUR per month.

## Decision

A rules engine runs on every incident. The LLM (Claude, model `claude-opus-5-5` by default, configurable) gets an anonymised, deduplicated context and must answer in a JSON schema; guardrails drop any evidence whose quote is not verbatim in the context and mark destructive commands as high risk. A daily call cap and a monthly USD budget stop the LLM, the rules engine keeps answering.

## Consequences

No automatic remediation. A cheaper model (for example `claude-haiku-5-5`) is one environment variable away (`AIOPS_MODEL`).
