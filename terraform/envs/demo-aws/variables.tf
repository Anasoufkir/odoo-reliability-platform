variable "region" {
  description = "AWS region."
  type        = string
  default     = "eu-west-3"
}

variable "name" {
  description = "Environment name prefix."
  type        = string
  default     = "erp-demo"
}

variable "ssh_allowed_cidrs" {
  description = "Admin CIDRs allowed on SSH. Empty = SSM only."
  type        = list(string)
  default     = []
}

variable "ssh_public_key" {
  description = "Public SSH key for Ansible. Null = SSM only."
  type        = string
  default     = null
}

variable "backup_bucket_name" {
  description = "Backup bucket created by envs/aws-shared (restore drills read from it)."
  type        = string
  default     = null
}

variable "enable_eks" {
  description = "Also create the optional EKS cluster (K8-06)."
  type        = bool
  default     = false
}
