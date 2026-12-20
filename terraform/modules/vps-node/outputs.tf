output "service_name" {
  description = "OVHcloud service name of the VPS."
  value       = local.service_name
}

output "ipv4" {
  description = "Public IPv4 address of the VPS."
  value       = local.ipv4
}

output "ipv6" {
  description = "Public IPv6 addresses of the VPS (not covered by the edge firewall, see UFW)."
  value       = local.ipv6_addresses
}

output "fqdn" {
  description = "Fully qualified domain name of the ERP."
  value       = local.fqdn
}

output "firewall_rules" {
  description = "Edge firewall rules, indexed by name, with their sequence."
  value       = { for k, r in local.firewall_rules : k => "${r.sequence}: ${r.action} ${r.protocol}${r.port == null ? "" : " dport ${r.port}"}${r.source_port == null ? "" : " sport ${r.source_port}"}${r.source == null ? "" : " from ${r.source}"}" }
}

output "ansible_inventory_host" {
  description = "Host line for the Ansible VPS inventory."
  value       = "${local.fqdn} ansible_host=${local.ipv4}"
}
