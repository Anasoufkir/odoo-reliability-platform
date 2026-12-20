terraform {
  required_version = ">= 1.9.0, < 2.0.0"

  required_providers {
    ovh = {
      source  = "ovh/ovh"
      version = "~> 2.27"
    }
  }

  # TF-05: GitLab-managed state. Address, lock and credentials are passed
  # through TF_HTTP_* environment variables (see Makefile and CI).
  backend "http" {}
}
