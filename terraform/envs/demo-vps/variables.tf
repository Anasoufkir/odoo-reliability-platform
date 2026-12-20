variable "ovh_endpoint" {
  description = "OVHcloud API endpoint."
  type        = string
  default     = "ovh-eu"
}

variable "vps_service_name" {
  description = "Service name of the existing VPS (vps-xxxx.vps.ovh.net)."
  type        = string
}

variable "dns_zone" {
  description = "DNS zone hosted at OVHcloud."
  type        = string
  default     = "anasoufkir.com"
}

variable "dns_subdomain" {
  description = "Sub-domain of the ERP."
  type        = string
  default     = "erp"
}

variable "ssh_allowed_cidrs" {
  description = "IPv4 CIDRs allowed to reach SSH."
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "manage_firewall" {
  description = "Manage the OVHcloud edge firewall of the VPS IP. Set to false on a VPS shared with other services: its final deny-all rule would block their ports."
  type        = bool
  default     = true
}

variable "manage_dns" {
  description = "Create the A record in the OVHcloud DNS zone. Set to false when the zone is hosted elsewhere."
  type        = bool
  default     = true
}
