# TF-01: erp.anasoufkir.com -> VPS IPv4.

resource "ovh_domain_zone_record" "a" {
  count = var.manage_dns ? 1 : 0

  zone      = var.dns_zone
  subdomain = var.dns_subdomain
  fieldtype = "A"
  ttl       = var.dns_ttl
  target    = local.ipv4
}
