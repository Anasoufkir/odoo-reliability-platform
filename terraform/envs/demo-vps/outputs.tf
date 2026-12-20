output "ipv4" {
  description = "Public IPv4 address of the VPS."
  value       = module.vps.ipv4
}

output "fqdn" {
  description = "ERP FQDN."
  value       = module.vps.fqdn
}

output "firewall_rules" {
  description = "Edge firewall rules applied to the VPS."
  value       = module.vps.firewall_rules
}

output "ansible_inventory_host" {
  description = "Host line for ansible/inventories/vps."
  value       = module.vps.ansible_inventory_host
}
