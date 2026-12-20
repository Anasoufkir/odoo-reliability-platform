# Offline unit tests: terraform test (mocked OVHcloud provider, no API call,
# nothing is created even with command = apply).

mock_provider "ovh" {
  mock_data "ovh_vps" {
    defaults = {
      ips = ["2001:db8::10", "198.51.100.10"]
    }
  }
}

variables {
  service_name = "vps-1a2b3c4d.vps.ovh.net"
}

run "existing_vps_defaults" {
  command = apply

  assert {
    condition     = output.ipv4 == "198.51.100.10"
    error_message = "IPv4 must be extracted from the VPS IP list."
  }

  assert {
    condition     = output.fqdn == "erp.anasoufkir.com"
    error_message = "Default FQDN must be erp.anasoufkir.com."
  }

  assert {
    condition     = length(ovh_vps.this) == 0
    error_message = "No VPS must be ordered by default."
  }

  assert {
    condition     = ovh_domain_zone_record.a[0].target == "198.51.100.10" && ovh_domain_zone_record.a[0].fieldtype == "A"
    error_message = "A record must point to the VPS IPv4."
  }

  assert {
    condition     = length(ovh_ip_firewall_rule.this) == 8
    error_message = "Expected 7 permit rules and 1 final deny."
  }

  assert {
    condition     = ovh_ip_firewall_rule.this["deny-all"].sequence == 19 && ovh_ip_firewall_rule.this["deny-all"].action == "deny"
    error_message = "Last rule must be a deny at sequence 19."
  }

  assert {
    condition     = output.firewall_rules["ssh-0"] == "2: permit tcp dport 22"
    error_message = "SSH must be open from any source by default."
  }
}

run "ssh_restricted_to_cidrs" {
  command = apply

  variables {
    ssh_allowed_cidrs = ["203.0.113.10/32", "192.0.2.0/24"]
  }

  assert {
    condition     = output.firewall_rules["ssh-1"] == "3: permit tcp dport 22 from 192.0.2.0/24"
    error_message = "One SSH rule per allowed CIDR."
  }

  assert {
    condition     = length([for r in ovh_ip_firewall_rule.this : r if r.destination_port == 22]) == 2
    error_message = "Expected exactly 2 SSH rules."
  }
}

run "dns_and_firewall_disabled" {
  command = apply

  variables {
    manage_dns      = false
    manage_firewall = false
  }

  assert {
    condition     = length(ovh_domain_zone_record.a) == 0 && length(ovh_ip_firewall.this) == 0 && length(ovh_ip_firewall_rule.this) == 0
    error_message = "DNS and firewall resources must be skipped."
  }
}

run "missing_service_name_is_rejected" {
  command = plan

  variables {
    service_name = null
  }

  expect_failures = [var.service_name]
}
