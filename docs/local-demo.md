# Local demo (Docker, no VPS)

Runs Odoo 18, PostgreSQL 16, Loki, Grafana Alloy, Prometheus, Grafana and the
AIOps CLI on your laptop with Docker Compose (`local/compose.yml`). It shows the
log pipeline (labels `service`, `env`, `pid`), three chaos scenarios and the
AIOps diagnosis. Demo passwords, no TLS, ports bound to 127.0.0.1 only.

Not covered locally: Nginx/TLS (`cert-expired`), disk filling (`disk-full`),
Alertmanager, SLO rules and backups. Those run on the VPS.

## Prerequisites

- Docker Engine 24+ or Docker Desktop with Compose v2 and Buildx (`docker compose version`, `docker buildx version`).
  With the Ubuntu packages (`docker.io`), install both plugins: `sudo apt install docker-compose-v2 docker-buildx`.
- About 6 GB of free disk space (images) and 4 GB of RAM for Docker.
- `make`, `curl`, `bash` (on Windows: WSL 2).

## Run

```bash
make local-up
make local-chaos-lock
make local-diagnose SCENARIO=lock
make local-chaos-stop-lock
```

- ERP: http://127.0.0.1:8069 (database `erp`, user `admin`, password `admin`; change it at first login).
- Grafana: http://127.0.0.1:3000, open as Admin without login (or sign in with
  `admin` / `admin`). Dashboards > folder **Odoo Reliability**: the PostgreSQL
  dashboard and the log panels of the ERP dashboard work locally; panels fed by
  Nginx, node_exporter, blackbox or backups exist only on the VPS.
  Explore > Loki: `{service="postgresql"} |= "still waiting"`.
- Reports: `incidents/*.md`, measurements: `incidents/benchmark.csv`.

The first `make local-up` builds the ERP image and initialises the database
(a few minutes). `make local-diagnose` builds the AIOps image the first time.

## Scenarios

| Command | What happens | Expected category |
|---|---|---|
| `make local-chaos-lock` | `LOCK TABLE res_users` held 5 min, login requests wait | `lock_contention` |
| `make local-chaos-connections` | 45 idle sessions against `max_connections=40` | `connection_saturation` |
| `make local-chaos-module-error` | installs `chaos/addons/chaos_broken_module`, calls the broken route | `application_error` |

Stop each one with `make local-chaos-stop-<name>`. With `SCENARIO=...`, the
diagnosis window starts 10 s before the scenario marker, so the lines of the
previous scenario are left out. Without it, the window is `SINCE` (10 min) and
older lines weigh less than fresh ones.

The `connections` scenario runs its 45 idle clients in a separate container
(`chaos-connections`, profile `chaos`); stopping it removes that container.

## Captures

What one run looks like, end to end (lock scenario):

![Lock incident: inject, observe, diagnose, report](img/demo-lock-incident.gif)

AIOps output for the module-error scenario:

![AIOps diagnosis of module-error](img/demo-aiops-module-error.png)

Measurement runs of 2026-12-20 (the figures in `incidents/benchmark.csv`):

ERP dashboard: Odoo errors per minute and log lines by level (the Nginx panels
are empty locally).

![ERP dashboard](img/local-grafana-erp.png)

PostgreSQL dashboard (postgres_exporter):

![PostgreSQL dashboard](img/local-grafana-postgresql.png)

Lock waits during the `lock` scenario:

![Lock waits](img/local-grafana-lock-waits.png)

## With the LLM

The rules engine answers by default (`AIOPS_DISABLE_LLM=1`). To try the LLM:

```bash
export ANTHROPIC_API_KEY=...
AIOPS_DISABLE_LLM=0 make local-diagnose SCENARIO=lock
```

The monthly budget and the daily cap of the AIOps module still apply.

## Clean up

```bash
make local-down
```

This removes the containers and the local volumes (database, filestore, Loki).
