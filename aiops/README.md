# AIOps module (AI-01 to AI-08)

Diagnoses an ERP incident in minutes: collects the incident window from
Loki, Prometheus and `pg_stat_activity`, rebuilds the chain
request -> Odoo worker PID -> PostgreSQL backend PID -> error, sends a
reduced and anonymised context to Claude, checks every cited log line,
and publishes a Markdown report, a Grafana annotation and a chat message.

It **never executes anything**: actions are recommendations for a human.

```bash
pip install -e '.[dev]'
pytest
aiops diagnose --since 15m --no-llm
aiops diagnose --since 15m --scenario lock
aiops serve --listen 127.0.0.1:9095
```

| Variable | Default | Role |
| --- | --- | --- |
| `ANTHROPIC_API_KEY` | none | Enables the LLM analyzer (without it, rule-based fallback) |
| `AIOPS_MODEL` | `claude-opus-5-5` | Model id (`claude-haiku-5-5` costs about 40 times less) |
| `AIOPS_EFFORT` | `medium` | Reasoning effort |
| `AIOPS_MONTHLY_BUDGET_USD` | `5` | Hard monthly cap, estimated from returned token usage |
| `AIOPS_MAX_DIAGNOSES_PER_DAY` | `20` | Daily cap on LLM calls |
| `AIOPS_LOKI_URL`, `AIOPS_PROMETHEUS_URL`, `AIOPS_PG_DSN` | local | Sources |
| `AIOPS_INCIDENTS_DIR` | `incidents` | Reports and `benchmark.csv` |
| `AIOPS_GRAFANA_URL`, `AIOPS_GRAFANA_TOKEN`, `AIOPS_CHAT_WEBHOOK_URL` | none | Restitution |

The prompt is versioned in `prompts/diagnose.v1.md`; the report records the
engine and prompt version that produced each diagnosis.
