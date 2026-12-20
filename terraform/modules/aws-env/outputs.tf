output "vpc_id" {
  description = "VPC id."
  value       = aws_vpc.this.id
}

output "public_subnet_ids" {
  description = "Public subnet ids."
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "Private subnet ids."
  value       = aws_subnet.private[*].id
}

output "app_public_ip" {
  description = "Elastic IP of the ERP instance."
  value       = aws_eip.app.public_ip
}

output "app_instance_id" {
  description = "EC2 instance id (aws ssm start-session --target <id>)."
  value       = aws_instance.app.id
}

output "app_security_group_id" {
  description = "Security group of the application."
  value       = aws_security_group.app.id
}

output "db_endpoint" {
  description = "RDS endpoint (host:port)."
  value       = aws_db_instance.this.endpoint
}

output "db_address" {
  description = "RDS hostname."
  value       = aws_db_instance.this.address
}

output "db_master_secret_arn" {
  description = "Secrets Manager ARN of the RDS master password."
  value       = aws_db_instance.this.master_user_secret[0].secret_arn
}

output "ansible_inventory_host" {
  description = "Host line for ansible/inventories/aws."
  value       = "erp-aws ansible_host=${aws_eip.app.public_ip} erp_db_host=${aws_db_instance.this.address}"
}
