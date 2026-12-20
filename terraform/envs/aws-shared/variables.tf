variable "region" {
  description = "AWS region."
  type        = string
  default     = "eu-west-3"
}

variable "gitlab_url" {
  description = "GitLab instance URL used as OIDC issuer."
  type        = string
  default     = "https://gitlab.com"
}

variable "gitlab_project_path" {
  description = "GitLab project path allowed to assume the CI roles (group/project). Null = no GitLab trust."
  type        = string
  default     = null
}

variable "github_repository" {
  description = "GitHub repository allowed to assume the CI roles (owner/repo). Null = no GitHub trust."
  type        = string
  default     = null
}

variable "backup_retention_days" {
  description = "Days before backups (current and previous versions) expire in S3."
  type        = number
  default     = 30
}
