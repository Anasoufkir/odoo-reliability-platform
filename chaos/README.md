# Chaos scenarios (AI-07)

Five reproducible incidents used to test the alerting, the runbooks and the
AIOps diagnosis. Each script takes `start`, `stop` or `status`, is idempotent,
and is stopped automatically after `CHAOS_MAX_DURATION` (15 minutes by default)
by a transient systemd timer, so a forgotten scenario cannot run all night.

| Scenario | What it does | Expected alert | Expected diagnosis |
|---|---|---|---|
| `lock` | `LOCK TABLE res_users IN ACCESS EXCLUSIVE MODE` held by a `chaos-lock` session, then login page requests | `ErpLatencyP95High`, `PostgresLongActiveQuery` | `lock_contention` |
| `disk-full` | fills the PostgreSQL filesystem as the `postgres` user (the root reserve stays free) | `HostDiskAlmostFull`, `HostDiskWillFillIn4Hours` | `disk_full` |
| `connections` | opens idle connections with a throwaway role until `max_connections` | `PostgresConnectionsSaturated` | `connection_saturation` |
| `module-error` | installs `addons/chaos_broken_module` (computed field raising `KeyError`) and calls it | `ErpErrorLogsSpike`, `ErpErrorBudgetFastBurn` | `application_error` |
| `cert-expired` | Nginx serves a self-signed certificate that expired yesterday | `TlsCertificateInvalid`, `ErpDown` | `tls_certificate` |

Earliest time an alert can fire after `start`, from its `for` clause and its
rate window (the scenarios keep sending requests until `stop`, so the symptom
lasts):

| Alert | Earliest | Why |
|---|---|---|
| `ErpErrorBudgetFastBurn` | about 3 min | 5 min and 1 h windows, then `for: 2m` |
| `PostgresConnectionsSaturated` | about 3 min | `for: 2m` after the first scrape above 85 % |
| `ErpErrorLogsSpike` | about 6 min | rate above 0.1/s after about 30 s, then `for: 5m` |
| `ErpLatencyP95High` | about 11 min | p95 over 5 min, then `for: 10m` |

Read the alerts before `stop`: `ErpLatencyP95High` needs the lock scenario to
run 12 minutes (the auto-stop is at 15).

The "expected" columns are what the scenario is designed to trigger. They must
be confirmed on a real run: fill the results table below with what you
actually observe.

## Run

```bash
make chaos-lock
make chaos-status-lock
make chaos-stop-lock
```

or directly with Ansible:

```bash
cd ansible
ansible-playbook playbooks/chaos.yml -e scenario=lock -e chaos_action=start
```

Benchmark the AIOps diagnosis while the scenario runs (the time to diagnosis
is measured from the `/var/lib/erp-chaos/<scenario>.started` marker):

```bash
ssh deploy@erp-vps sudo aiops diagnose --since 15m --scenario lock
```

Each run appends a line to `/var/lib/aiops/incidents/benchmark.csv`.

## Safety

- Only on the demo VPS. Never on a machine with real data.
- `disk-full` writes as the `postgres` user, so the 5 % ext4 root reserve keeps
  sshd, journald and the stop command working.
- `connections` keeps the superuser reserved slots free: `stop` can always
  connect.
- `cert-expired` never touches the Let's Encrypt files; it swaps the Nginx
  snippet `/etc/nginx/snippets/erp-tls.conf`, and the Ansible `nginx` role
  restores it anyway.
- Every action is logged in `/var/log/erp-chaos.log`.

## Local Docker runs (2026-12-20)

![AIOps diagnosis during the lock scenario](../docs/img/demo-aiops-lock.png)

Measured with `make local-chaos-<name>` and `make local-diagnose SCENARIO=<name>`
(rules engine, no LLM), from `incidents/benchmark.csv`. No Alertmanager locally.

| Date (UTC) | Scenario | AIOps category | Correct | Confidence | Time to diagnosis | Notes |
|---|---|---|---|---|---|---|
| 2026-12-20 22:59 | lock | lock_contention | yes | high | 71.8 s | |
| 2026-12-20 23:01 | connections | connection_saturation | yes | medium | 15.2 s | |
| 2026-12-20 23:01 | module-error | connection_saturation | no | medium | 12.0 s | stale lines of the previous scenario in the window; fixed in `4a0ee86` |
| 2026-12-20 23:18 | module-error | application_error | yes | medium | 54.3 s | after the fix |
| 2026-12-20 23:33 | lock | lock_contention | yes | high | 53.1 s | |

## Results on the VPS (to fill from real runs)

| Date | Scenario | Alert fired (time from start) | AIOps category | Correct | Time to diagnosis | Notes |
|---|---|---|---|---|---|---|
| à mesurer | lock | | | | | |
| à mesurer | disk-full | | | | | |
| à mesurer | connections | | | | | |
| à mesurer | module-error | | | | | |
| à mesurer | cert-expired | | | | | |
