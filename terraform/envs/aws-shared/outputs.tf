output "state_bucket" {
  description = "Terraform state bucket for envs/demo-aws."
  value       = aws_s3_bucket.state.id
}

output "backup_bucket" {
  description = "Encrypted, versioned backup bucket (BK-01)."
  value       = aws_s3_bucket.backups.id
}

output "vps_backup_user" {
  description = "IAM user used by the VPS to upload backups (create its key out of band)."
  value       = aws_iam_user.vps_backup.name
}

output "ci_role_arns" {
  description = "CI roles to assume through OIDC."
  value       = { for k, r in aws_iam_role.ci : k => r.arn }
}
