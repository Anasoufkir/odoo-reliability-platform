# ---------------------------------------------------------------------------
# VPS: reference an existing one (default) or order a new one
# ---------------------------------------------------------------------------

variable "order_new_vps" {
  description = "If true, order a new VPS through the OVHcloud order workflow (billed). If false, reference the existing VPS given by service_name."
  type        = bool
  default     = false
}

variable "service_name" {
  description = "Service name of an existing VPS (e.g. vps-1a2b3c4d.vps.ovh.net). Required when order_new_vps is false."
  type        = string
  default     = null

  validation {
    condition     = var.order_new_vps || (var.service_name != null && can(regex("^vps-[a-z0-9-]+\\.vps\\.ovh\\.(net|ca|us)$", var.service_name)))
    error_message = "service_name must be set to an existing VPS service name (vps-xxxx.vps.ovh.net) when order_new_vps is false."
  }
}

variable "display_name" {
  description = "Display name of the VPS in the OVHcloud control panel (only used when ordering)."
  type        = string
  default     = "odoo-reliability-platform"
}

variable "ovh_subsidiary" {
  description = "OVHcloud subsidiary used for billing when ordering (e.g. FR)."
  type        = string
  default     = "FR"
}

variable "plan_code" {
  description = "VPS plan code from the OVHcloud catalog (GET /order/catalog/public/vps). Choose a 4 vCPU / 8 GB plan."
  type        = string
  default     = null

  validation {
    condition     = !var.order_new_vps || var.plan_code != null
    error_message = "plan_code is required when order_new_vps is true."
  }
}

variable "datacenter" {
  description = "Datacenter code used when ordering (e.g. GRA, SBG, RBX)."
  type        = string
  default     = "GRA"
}

variable "os_name" {
  description = "Operating system label from the catalog used when ordering."
  type        = string
  default     = "Ubuntu 24.04"
}

variable "image_id" {
  description = "Image id to install (GET /vps/{serviceName}/images/available). Required by OVHcloud when ssh_public_key is set at order time."
  type        = string
  default     = null
}

variable "ssh_public_key" {
  description = "Public SSH key installed at order time. Ignored for an existing VPS (Ansible manages keys afterwards)."
  type        = string
  default     = null
}

# ---------------------------------------------------------------------------
# DNS
# ---------------------------------------------------------------------------

variable "manage_dns" {
  description = "If true, manage the A record in an OVHcloud-hosted DNS zone."
  type        = bool
  default     = true
}

variable "dns_zone" {
  description = "DNS zone hosted at OVHcloud."
  type        = string
  default     = "anasoufkir.com"
}

variable "dns_subdomain" {
  description = "Sub-domain pointing to the VPS (erp -> erp.anasoufkir.com)."
  type        = string
  default     = "erp"
}

variable "dns_ttl" {
  description = "TTL of the DNS record in seconds (OVHcloud minimum is 60)."
  type        = number
  default     = 300

  validation {
    condition     = var.dns_ttl >= 60
    error_message = "dns_ttl must be at least 60 seconds."
  }
}

# ---------------------------------------------------------------------------
# Network firewall (OVHcloud edge, stateless, IPv4 only)
# ---------------------------------------------------------------------------

variable "manage_firewall" {
  description = "If true, manage the OVHcloud Edge Network Firewall of the VPS IPv4 address."
  type        = bool
  default     = true
}

variable "firewall_enabled" {
  description = "Whether the edge firewall is active. Keep rules managed but set false to bypass it during troubleshooting."
  type        = bool
  default     = true
}

variable "ssh_allowed_cidrs" {
  description = "IPv4 CIDRs allowed to reach SSH (22/tcp). Use [\"0.0.0.0/0\"] to allow any source (fail2ban still applies)."
  type        = list(string)
  default     = ["0.0.0.0/0"]

  validation {
    condition     = length(var.ssh_allowed_cidrs) >= 1 && length(var.ssh_allowed_cidrs) <= 10 && alltrue([for c in var.ssh_allowed_cidrs : can(cidrnetmask(c))])
    error_message = "ssh_allowed_cidrs must contain between 1 and 10 valid IPv4 CIDRs."
  }
}

variable "public_tcp_ports" {
  description = "TCP ports open to the whole Internet (SE-03: 80 and 443 only)."
  type        = list(number)
  default     = [80, 443]
}
