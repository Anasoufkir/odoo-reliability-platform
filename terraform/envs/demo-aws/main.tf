# TF-04 / TF-07: ephemeral AWS environment, created by make aws-up and
# fully destroyed by make aws-down.

module "env" {
  source = "../../modules/aws-env"

  name               = var.name
  ssh_allowed_cidrs  = var.ssh_allowed_cidrs
  ssh_public_key     = var.ssh_public_key
  backup_bucket_name = var.backup_bucket_name
}

module "eks" {
  source = "../../modules/eks"
  count  = var.enable_eks ? 1 : 0

  name                         = "${var.name}-eks"
  subnet_ids                   = module.env.public_subnet_ids
  endpoint_public_access_cidrs = length(var.ssh_allowed_cidrs) > 0 ? var.ssh_allowed_cidrs : ["0.0.0.0/0"]
}
