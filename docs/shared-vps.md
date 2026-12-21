# Deploying on a VPS that already runs other services

The default playbooks assume a blank VPS dedicated to the platform. On a VPS
that already hosts other sites or containers, several steps would change the
whole host. `shared_host: true` turns them off, and `make preflight` checks the
host before anything is installed.

## What the default deployment changes on the host

| Step | Default behaviour | Risk for existing services | With `shared_host: true` |
|---|---|---|---|
| Terraform `manage_firewall` | OVHcloud edge firewall: 22, 80, 443, then deny all | Every other public port is cut | Set `manage_firewall = false` in `terraform.tfvars` |
| Terraform `manage_dns` | Creates the `erp` A record | Fails if the record exists | Keep `true` only if `erp.<zone>` is free |
| `common` SSH | `PermitRootLogin no`, keys only, `AllowUsers deploy` | Every other user is locked out of SSH | Skipped |
| `common` UFW | Default deny, only 22/80/443 open | Other public ports closed | Skipped (UFW left as it is) |
| `common` fail2ban, automatic updates, sysctls, journald, timezone | Host-wide settings | Changes behaviour of other services | Skipped, packages not installed |
| `common` users | Creates `deploy`, its `authorized_keys` replaced | None if `deploy` is new | Key added without removing others |
| `docker` | Installs docker-ce, rewrites `daemon.json`, restarts Docker | Swaps docker.io, restarts every container | Existing Docker kept as is; only `python3-docker` added |
| `nginx` | Removes the default site, sets `server_tokens off` globally | Can break a site served by the default vhost; duplicate directive | Default site kept, no global directive |
| `nginx` | Adds `erp.<domain>` vhost and a Let's Encrypt certificate for it | None: separate `server_name` and certificate | Same |
| `postgresql` | PostgreSQL 16 on 5432 with tuned settings, then restart | An existing cluster on 5432 is reconfigured and restarted | Blocked by `make preflight` (see below) |
| Monitoring, Odoo, AIOps | Containers on 127.0.0.1: 3000, 3100, 8069, 8072, 9090, 9093, 9095, 9100, 9113, 9115, 9187, 12345, 8080 | Port clash | Blocked by `make preflight` |

## Steps

1. Take an OVHcloud snapshot of the VPS (Control panel > VPS > Snapshot).
   It is the rollback if anything goes wrong.
2. Inventory what runs on the VPS (read-only):

   ```bash
   sudo ss -tlnp
   sudo docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Ports}}'
   systemctl list-units --type=service --state=running --no-pager
   sudo ufw status verbose
   sudo nginx -T 2>/dev/null | grep -E 'server_name|listen' | sort -u
   ls /etc/postgresql 2>/dev/null; df -h /; free -h
   ```

3. Set `shared_host: true` in `ansible/inventories/vps/group_vars/all/main.yml`
   and `manage_firewall = false` in `terraform/envs/demo-vps/terraform.tfvars`.
4. Run `make preflight`. It changes nothing and stops on:
   - a port the platform needs that is already taken;
   - a proxy other than Nginx on 80/443 (Caddy, Traefik, Apache, a container);
   - other services running while `shared_host` is still `false`.
5. Ubuntu releases newer than 24.04: preflight also checks that
   apt.postgresql.org has a suite for the release, since the `postgresql`
   role installs PostgreSQL 16 from it.
6. Only when preflight passes: `make tf-plan` (check that no firewall rule is
   planned), `make tf-apply`, then `make ansible-site`.

## Terraform without a GitLab project

The default state backend is GitLab (TF-05). Until the GitLab project exists,
add `TF_BACKEND=local`: the state is written to `terraform.tfstate` in the
env folder (git-ignored). Keep a copy of it outside the repository; it is the
only record of what Terraform manages. To move it to GitLab later, delete
`backend_override.tf` in the env folder and run `terraform init -migrate-state`
with the `TF_HTTP_*` variables of the Makefile exported.

Grafana (TF-03), first:

1. In Grafana: Administration > Users and access > Service accounts > Add
   service account, role Admin, then Add service account token. Put the
   token in `.env` as `GRAFANA_AUTH`, with
   `GRAFANA_URL=https://erp.<domain>/grafana` and
   `TF_VAR_prometheus_url=http://127.0.0.1:<prometheus_port>`.
2. `make grafana-plan TF_BACKEND=local`: 10 resources to add (3 data sources,
   2 folders, 4 dashboards, 1 alert rule group).
3. `make grafana-apply TF_BACKEND=local`, then `make grafana-plan
   TF_BACKEND=local` again: it must say "No changes".

Do not enable `monitoring_grafana_file_provisioning` as well: provisioned
data sources are read-only for the Grafana API, so the apply would fail.

Then the VPS and the DNS record (TF-01), only with `manage_firewall = false`:

1. OVHcloud API token (https://www.ovh.com/auth/api/createToken) with
   `GET /vps/*` and `GET`, `PUT`, `POST`, `DELETE` on `/domain/zone/<domain>/*`.
2. A record created by hand: find its id with
   `GET /domain/zone/<domain>/record?fieldType=A&subDomain=erp` in the
   OVHcloud API console, then `make tf-import-dns TF_BACKEND=local
   RECORD_ID=<id>`. Without the import, the apply would fail on a duplicate
   record.
3. `make tf-plan TF_BACKEND=local`: 0 to add and 0 to destroy. An in-place
   change of `ttl` only is expected if the TTL set by hand differs from
   `dns_ttl`. Anything on `ovh_ip_firewall*` means `manage_firewall` is still
   `true`: stop there.

## Port conflicts

Prometheus: if another Prometheus already uses 9090, set `prometheus_port`
(for example `9091`) in the inventory and `TF_VAR_prometheus_url` to the same
port for `make grafana-plan`.

PostgreSQL: the usual conflict is PostgreSQL already on 5432. Do not run `site.yml` in that
case: the `postgresql` role would rewrite its settings and restart it. The
options (a dedicated cluster on another port, or a database in the existing
cluster) depend on what is installed, so decide from the inventory.

## Another reverse proxy

If 80/443 belong to Caddy, Traefik or a container, Nginx cannot start. Route
`erp.<domain>` from that proxy to `127.0.0.1:8069` (and `/websocket` to
`127.0.0.1:8072`) and skip the `nginx` role; the HTTP SLI then needs the
proxy's access logs instead of Nginx's.

## Resource check

The platform adds Odoo (2 workers), PostgreSQL, Prometheus, Loki, Grafana,
Alloy and the exporters to what already runs. Check the free memory and disk
(`free -h`, `df -h /`) before deploying, and watch them during the first day.
