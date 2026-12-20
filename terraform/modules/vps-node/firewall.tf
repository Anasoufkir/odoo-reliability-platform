# TF-01 / SE-03: OVHcloud Edge Network Firewall in front of the VPS.
#
# This firewall is STATELESS and IPv4 only: return traffic of outbound
# connections (apt, Let's Encrypt, DNS, NTP) must be allowed explicitly.
# It is a first layer only; UFW on the host (Ansible role common, AN-01)
# remains the reference, including for IPv6.
# OVHcloud evaluates at most 20 rules (sequence 0-19), first match wins.

locals {
  ssh_any_source = contains(var.ssh_allowed_cidrs, "0.0.0.0/0")
  ssh_sources    = local.ssh_any_source ? [null] : var.ssh_allowed_cidrs

  base_rules = [
    { name = "icmp", protocol = "icmp", port = null, source = null, source_port = null, tcp_option = null },
    { name = "tcp-established", protocol = "tcp", port = null, source = null, source_port = null, tcp_option = "established" },
  ]

  ssh_rules = [
    for i, src in local.ssh_sources : {
      name        = "ssh-${i}"
      protocol    = "tcp"
      port        = 22
      source      = src
      source_port = null
      tcp_option  = null
    }
  ]

  public_rules = [
    for p in var.public_tcp_ports : {
      name        = "tcp-${p}"
      protocol    = "tcp"
      port        = p
      source      = null
      source_port = null
      tcp_option  = null
    }
  ]

  reply_rules = [
    { name = "dns-reply", protocol = "udp", port = null, source = null, source_port = 53, tcp_option = null },
    { name = "ntp-reply", protocol = "udp", port = null, source = null, source_port = 123, tcp_option = null },
  ]

  permit_rules = concat(local.base_rules, local.ssh_rules, local.public_rules, local.reply_rules)

  firewall_rules = var.manage_firewall ? merge(
    { for i, r in local.permit_rules : r.name => merge(r, { sequence = i, action = "permit" }) },
    { "deny-all" = { name = "deny-all", protocol = "ipv4", port = null, source = null, source_port = null, tcp_option = null, sequence = 19, action = "deny" } },
  ) : {}
}

resource "ovh_ip_firewall" "this" {
  count = var.manage_firewall ? 1 : 0

  ip             = "${local.ipv4}/32"
  ip_on_firewall = local.ipv4
  enabled        = var.firewall_enabled

  lifecycle {
    precondition {
      condition     = length(local.permit_rules) <= 19
      error_message = "Too many firewall rules: OVHcloud allows 20 (19 permit + final deny). Reduce ssh_allowed_cidrs or public_tcp_ports."
    }
  }
}

resource "ovh_ip_firewall_rule" "this" {
  for_each = local.firewall_rules

  ip             = ovh_ip_firewall.this[0].ip
  ip_on_firewall = ovh_ip_firewall.this[0].ip_on_firewall
  sequence       = each.value.sequence
  action         = each.value.action
  protocol       = each.value.protocol

  destination_port = each.value.port
  source           = each.value.source
  source_port      = each.value.source_port
  tcp_option       = each.value.tcp_option
}
