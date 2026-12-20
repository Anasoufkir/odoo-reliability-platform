variable "name" {
  description = "Name prefix for every resource (e.g. erp-demo)."
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,20}$", var.name))
    error_message = "name must be 3-21 lowercase alphanumeric characters or dashes."
  }
}

variable "vpc_cidr" {
  description = "CIDR of the VPC."
  type        = string
  default     = "10.40.0.0/16"
}

variable "az_count" {
  description = "Number of availability zones (one public and one private subnet each)."
  type        = number
  default     = 2

  validation {
    condition     = var.az_count >= 2 && var.az_count <= 3
    error_message = "az_count must be 2 or 3 (RDS needs two AZs)."
  }
}

variable "ssh_allowed_cidrs" {
  description = "CIDRs allowed to reach SSH on the application instance. Empty list = no SSH (use SSM Session Manager)."
  type        = list(string)
  default     = []
}

variable "instance_type" {
  description = "EC2 instance type for the ERP (4 GB RAM minimum for Odoo + exporters)."
  type        = string
  default     = "t3.medium"
}

variable "ssh_public_key" {
  description = "Public SSH key for the ubuntu user. Null = no key pair (SSM only)."
  type        = string
  default     = null
}

variable "db_instance_class" {
  description = "RDS instance class."
  type        = string
  default     = "db.t4g.micro"
}

variable "db_allocated_storage" {
  description = "RDS storage in GB."
  type        = number
  default     = 20
}

variable "db_name" {
  description = "Initial database name."
  type        = string
  default     = "erp"
}

variable "db_username" {
  description = "Master username of the RDS instance (password managed by RDS in Secrets Manager)."
  type        = string
  default     = "erp_admin"
}

variable "backup_bucket_name" {
  description = "Name of an existing S3 backup bucket the instance may read (restore). Null = no S3 access."
  type        = string
  default     = null
}

variable "tags" {
  description = "Extra tags applied to every resource."
  type        = map(string)
  default     = {}
}
