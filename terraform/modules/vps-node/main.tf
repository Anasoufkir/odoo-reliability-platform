# TF-01: create or reference the VPS, then expose its IPv4 address.

resource "ovh_vps" "this" {
  count = var.order_new_vps ? 1 : 0

  display_name   = var.display_name
  ovh_subsidiary = var.ovh_subsidiary
  image_id       = var.image_id
  public_ssh_key = var.ssh_public_key

  plan = [
    {
      duration     = "P1M"
      plan_code    = var.plan_code
      pricing_mode = "default"
      configuration = [
        { label = "vps_datacenter", value = var.datacenter },
        { label = "vps_os", value = var.os_name },
      ]
    }
  ]

  lifecycle {
    # Destroying this resource terminates the OVHcloud service.
    prevent_destroy = true
    # Changing these after the order would trigger a reinstall or a new order.
    ignore_changes = [plan, image_id, public_ssh_key]
  }
}

locals {
  service_name = var.order_new_vps ? ovh_vps.this[0].service_name : var.service_name
}

data "ovh_vps" "this" {
  service_name = local.service_name
}

locals {
  ipv4_addresses = sort([for ip in data.ovh_vps.this.ips : ip if can(regex("^\\d{1,3}(\\.\\d{1,3}){3}$", ip))])
  ipv6_addresses = sort([for ip in data.ovh_vps.this.ips : ip if strcontains(ip, ":")])
  ipv4           = local.ipv4_addresses[0]
  fqdn           = var.dns_subdomain == "" ? var.dns_zone : "${var.dns_subdomain}.${var.dns_zone}"
}
