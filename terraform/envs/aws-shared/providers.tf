provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project   = "odoo-reliability-platform"
      Env       = "shared"
      ManagedBy = "terraform"
    }
  }
}
