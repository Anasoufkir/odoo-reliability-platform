# Long-lived, near-zero-cost AWS resources that must survive
# make aws-down: Terraform state bucket, encrypted backup bucket (BK-01),
# OIDC trust for CI (SE-05) and the upload-only identity of the VPS.

data "aws_caller_identity" "current" {}

locals {
  account_id    = data.aws_caller_identity.current.account_id
  state_bucket  = "odoo-reliability-platform-tfstate-${local.account_id}"
  backup_bucket = "odoo-reliability-platform-backups-${local.account_id}"
}

# ---------------------------------------------------------------------------
# Buckets
# ---------------------------------------------------------------------------

resource "aws_s3_bucket" "state" {
  bucket = local.state_bucket

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_s3_bucket" "backups" {
  bucket = local.backup_bucket

  lifecycle {
    prevent_destroy = true
  }
}

locals {
  buckets = {
    state   = aws_s3_bucket.state
    backups = aws_s3_bucket.backups
  }
}

resource "aws_s3_bucket_versioning" "this" {
  for_each = local.buckets

  bucket = each.value.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "this" {
  for_each = local.buckets

  bucket = each.value.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "this" {
  for_each = local.buckets

  bucket                  = each.value.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "this" {
  for_each = local.buckets

  bucket = each.value.id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

data "aws_iam_policy_document" "tls_only" {
  for_each = local.buckets

  statement {
    sid     = "DenyInsecureTransport"
    effect  = "Deny"
    actions = ["s3:*"]
    resources = [
      each.value.arn,
      "${each.value.arn}/*",
    ]
    principals {
      type        = "*"
      identifiers = ["*"]
    }
    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "this" {
  for_each = local.buckets

  bucket = each.value.id
  policy = data.aws_iam_policy_document.tls_only[each.key].json
}

resource "aws_s3_bucket_lifecycle_configuration" "backups" {
  bucket = aws_s3_bucket.backups.id

  rule {
    id     = "expire-backups"
    status = "Enabled"

    filter {}

    expiration {
      days = var.backup_retention_days
    }

    noncurrent_version_expiration {
      noncurrent_days = 7
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }

  depends_on = [aws_s3_bucket_versioning.this]
}

resource "aws_s3_bucket_lifecycle_configuration" "state" {
  bucket = aws_s3_bucket.state.id

  rule {
    id     = "expire-old-state-versions"
    status = "Enabled"

    filter {}

    noncurrent_version_expiration {
      noncurrent_days = 90
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }

  depends_on = [aws_s3_bucket_versioning.this]
}

# ---------------------------------------------------------------------------
# VPS backup identity: upload-only, no delete, no list of other prefixes.
# The access key is created out of band (aws iam create-access-key) and
# stored in Ansible Vault, so it never lands in the Terraform state.
# ---------------------------------------------------------------------------

resource "aws_iam_user" "vps_backup" {
  name = "erp-vps-backup"
  path = "/odoo-reliability-platform/"
}

data "aws_iam_policy_document" "vps_backup" {
  statement {
    sid       = "PutBackups"
    actions   = ["s3:PutObject"]
    resources = ["${aws_s3_bucket.backups.arn}/vps/*"]
  }

  statement {
    sid       = "ReadBackupsForRestore"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.backups.arn}/vps/*"]
  }

  statement {
    sid       = "ListVpsPrefix"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.backups.arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["vps/*"]
    }
  }
}

resource "aws_iam_user_policy" "vps_backup" {
  name   = "s3-backups"
  user   = aws_iam_user.vps_backup.name
  policy = data.aws_iam_policy_document.vps_backup.json
}
