terraform {
  required_version = ">= 1.10.0, < 2.0.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  # TF-05: S3 state with native S3 locking (use_lockfile, see ADR-005).
  # Values come from -backend-config (see Makefile target aws-init).
  backend "s3" {}
}
