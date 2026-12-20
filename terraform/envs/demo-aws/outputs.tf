output "app_public_ip" {
  description = "Elastic IP of the ERP instance."
  value       = module.env.app_public_ip
}

output "app_instance_id" {
  description = "Instance id for SSM sessions."
  value       = module.env.app_instance_id
}

output "db_address" {
  description = "RDS hostname."
  value       = module.env.db_address
}

output "db_master_secret_arn" {
  description = "Secrets Manager ARN of the RDS master password."
  value       = module.env.db_master_secret_arn
}

output "ansible_inventory_host" {
  description = "Host line for ansible/inventories/aws."
  value       = module.env.ansible_inventory_host
}

output "eks_cluster_name" {
  description = "EKS cluster name when enable_eks = true."
  value       = var.enable_eks ? module.eks[0].cluster_name : null
}
