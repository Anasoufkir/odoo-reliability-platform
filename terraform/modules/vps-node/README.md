# Module `vps-node` (TF-01)

Creates or references an OVHcloud VPS, points `erp.<zone>` to it and manages
its OVHcloud Edge Network Firewall.

## Modes

| `order_new_vps` | Behaviour |
| --- | --- |
| `false` (default) | References an existing VPS by `service_name` (read through the `ovh_vps` data source). Nothing is ordered or billed. |
| `true` | Orders a new VPS (`ovh_vps` resource, monthly plan). Protected by `prevent_destroy`: destroying it terminates the service. |

## Resources

- `ovh_vps.this` (only when `order_new_vps = true`)
- `ovh_domain_zone_record.a`: A record `dns_subdomain.dns_zone` (zone hosted at OVHcloud)
- `ovh_ip_firewall.this` + `ovh_ip_firewall_rule.this`: stateless IPv4 edge firewall

Default firewall rules (first match wins, 20 rules maximum):

| Seq | Action | Match |
| --- | --- | --- |
| 0 | permit | ICMP |
| 1 | permit | TCP established (return traffic) |
| 2 | permit | TCP 22 from `ssh_allowed_cidrs` (one rule per CIDR) |
| n | permit | TCP 80, 443 |
| n | permit | UDP source port 53 (DNS replies), 123 (NTP replies) |
| 19 | deny | everything else (IPv4) |

IPv6 is not filtered by this firewall: UFW on the host (Ansible role `common`) covers it.

## Usage

```hcl
module "vps" {
  source = "../../modules/vps-node"

  service_name      = "vps-1a2b3c4d.vps.ovh.net"
  dns_zone          = "anasoufkir.com"
  dns_subdomain     = "erp"
  ssh_allowed_cidrs = ["203.0.113.10/32"]
}
```

## Required OVHcloud API rights

`GET /vps/*`, `GET|POST|PUT|DELETE /ip/*`, `GET|POST|PUT|DELETE /domain/zone/<zone>/*`
(including `POST /domain/zone/<zone>/refresh`), plus the order routes when `order_new_vps = true`.
