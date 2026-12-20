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
ansible-playbook playbooks/chaos.yml -e scenario=lock -e action=start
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

## Results (to fill from real runs)

| Date | Scenario | Alert fired (time from start) | AIOps category | Correct | Time to diagnosis | Notes |
|---|---|---|---|---|---|---|
| à mesurer | lock | | | | | |
| à mesurer | disk-full | | | | | |
| à mesurer | connections | | | | | |
| à mesurer | module-error | | | | | |
| à mesurer | cert-expired | | | | | |
