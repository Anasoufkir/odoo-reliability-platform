# TF-04: a new "client environment" = copy this folder and change
# vps_service_name, dns_subdomain and ssh_allowed_cidrs.

module "vps" {
  source = "../../modules/vps-node"

  service_name      = var.vps_service_name
  dns_zone          = var.dns_zone
  dns_subdomain     = var.dns_subdomain
  ssh_allowed_cidrs = var.ssh_allowed_cidrs
  manage_dns        = var.manage_dns
  manage_firewall   = var.manage_firewall
}
