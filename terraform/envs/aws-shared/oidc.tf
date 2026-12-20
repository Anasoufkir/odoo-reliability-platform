# SE-05: CI assumes short-lived roles through OIDC, no long-lived keys.
# Two roles per forge: plan (read-only, any ref) and apply (protected
# default branch only).

data "aws_iam_policy_document" "state_rw" {
  statement {
    sid       = "StateList"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.state.arn]
  }

  statement {
    sid       = "StateObjects"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = ["${aws_s3_bucket.state.arn}/*"]
  }
}

resource "aws_iam_policy" "state_rw" {
  name   = "erp-ci-terraform-state"
  policy = data.aws_iam_policy_document.state_rw.json
}

# Terraform creates IAM roles for EC2, flow logs and EKS: allow IAM only
# on erp-* names (PowerUserAccess excludes IAM).
data "aws_iam_policy_document" "scoped_iam" {
  statement {
    sid = "ScopedIam"
    actions = [
      "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:TagRole", "iam:UntagRole",
      "iam:UpdateAssumeRolePolicy", "iam:PassRole", "iam:ListRolePolicies", "iam:ListAttachedRolePolicies",
      "iam:PutRolePolicy", "iam:GetRolePolicy", "iam:DeleteRolePolicy",
      "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:ListInstanceProfilesForRole",
      "iam:CreateInstanceProfile", "iam:DeleteInstanceProfile", "iam:GetInstanceProfile",
      "iam:AddRoleToInstanceProfile", "iam:RemoveRoleFromInstanceProfile", "iam:TagInstanceProfile",
    ]
    resources = [
      "arn:aws:iam::${local.account_id}:role/erp-*",
      "arn:aws:iam::${local.account_id}:instance-profile/erp-*",
    ]
  }

  statement {
    sid       = "ServiceLinkedRoles"
    actions   = ["iam:CreateServiceLinkedRole"]
    resources = ["arn:aws:iam::${local.account_id}:role/aws-service-role/*"]
  }
}

resource "aws_iam_policy" "scoped_iam" {
  name   = "erp-ci-scoped-iam"
  policy = data.aws_iam_policy_document.scoped_iam.json
}

# ---------------------------------------------------------------------------
# GitLab
# ---------------------------------------------------------------------------

locals {
  gitlab_host = trimprefix(var.gitlab_url, "https://")
  forges = merge(
    var.gitlab_project_path == null ? {} : {
      gitlab = {
        provider_url = var.gitlab_url
        host         = local.gitlab_host
        audience     = var.gitlab_url
        plan_subs    = ["project_path:${var.gitlab_project_path}:*"]
        apply_subs   = ["project_path:${var.gitlab_project_path}:ref_type:branch:ref:main"]
      }
    },
    var.github_repository == null ? {} : {
      github = {
        provider_url = "https://token.actions.githubusercontent.com"
        host         = "token.actions.githubusercontent.com"
        audience     = "sts.amazonaws.com"
        plan_subs    = ["repo:${var.github_repository}:*"]
        apply_subs   = ["repo:${var.github_repository}:environment:demo-aws"]
      }
    },
  )
}

resource "aws_iam_openid_connect_provider" "this" {
  for_each = local.forges

  url            = each.value.provider_url
  client_id_list = [each.value.audience]
}

data "aws_iam_policy_document" "ci_assume" {
  for_each = {
    for pair in setproduct(keys(local.forges), ["plan", "apply"]) : "${pair[0]}-${pair[1]}" => {
      forge = pair[0]
      kind  = pair[1]
    }
  }

  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [aws_iam_openid_connect_provider.this[each.value.forge].arn]
    }
    condition {
      test     = "StringEquals"
      variable = "${local.forges[each.value.forge].host}:aud"
      values   = [local.forges[each.value.forge].audience]
    }
    condition {
      test     = "StringLike"
      variable = "${local.forges[each.value.forge].host}:sub"
      values   = each.value.kind == "plan" ? local.forges[each.value.forge].plan_subs : local.forges[each.value.forge].apply_subs
    }
  }
}

resource "aws_iam_role" "ci" {
  for_each = data.aws_iam_policy_document.ci_assume

  name                 = "erp-ci-${each.key}"
  assume_role_policy   = each.value.json
  max_session_duration = 3600
}

resource "aws_iam_role_policy_attachment" "ci_plan_readonly" {
  for_each = { for k, r in aws_iam_role.ci : k => r if endswith(k, "-plan") }

  role       = each.value.name
  policy_arn = "arn:aws:iam::aws:policy/ReadOnlyAccess"
}

resource "aws_iam_role_policy_attachment" "ci_apply_poweruser" {
  for_each = { for k, r in aws_iam_role.ci : k => r if endswith(k, "-apply") }

  role       = each.value.name
  policy_arn = "arn:aws:iam::aws:policy/PowerUserAccess"
}

resource "aws_iam_role_policy_attachment" "ci_apply_iam" {
  for_each = { for k, r in aws_iam_role.ci : k => r if endswith(k, "-apply") }

  role       = each.value.name
  policy_arn = aws_iam_policy.scoped_iam.arn
}

resource "aws_iam_role_policy_attachment" "ci_state" {
  for_each = aws_iam_role.ci

  role       = each.value.name
  policy_arn = aws_iam_policy.state_rw.arn
}
