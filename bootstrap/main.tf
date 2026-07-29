data "aws_caller_identity" "current" {}

resource "aws_iam_openid_connect_provider" "github_actions" {
  url = "https://token.actions.githubusercontent.com"

  client_id_list = [
    "sts.amazonaws.com",
  ]
}

data "aws_iam_policy_document" "github_actions_assume_role" {
  statement {
    effect = "Allow"

    actions = [
      "sts:AssumeRoleWithWebIdentity",
    ]

    principals {
      type = "Federated"
      identifiers = [
        aws_iam_openid_connect_provider.github_actions.arn,
      ]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values = [
        "sts.amazonaws.com",
      ]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values = [
        "repo:sowrabh-0@310095412/assignment-1@1314782584:pull_request",
        "repo:sowrabh-0@310095412/assignment-1@1314782584:ref:refs/heads/main",
        "repo:sowrabh-0@310095412/assignment-1@1314782584:environment:dev",
      ]
    }
  }
}

resource "aws_iam_role" "github_terraform" {
  name               = "copilot-studio-rag-github-terraform"
  assume_role_policy = data.aws_iam_policy_document.github_actions_assume_role.json
}

resource "aws_iam_role_policy_attachment" "power_user" {
  role       = aws_iam_role.github_terraform.name
  policy_arn = "arn:aws:iam::aws:policy/PowerUserAccess"
}

data "aws_iam_policy_document" "terraform_role_management" {
  statement {
    sid    = "ManageProjectRoles"
    effect = "Allow"

    actions = [
      "iam:CreateRole",
      "iam:DeleteRole",
      "iam:DeleteRolePolicy",
      "iam:GetRole",
      "iam:GetRolePolicy",
      "iam:ListAttachedRolePolicies",
      "iam:ListInstanceProfilesForRole",
      "iam:ListRolePolicies",
      "iam:PassRole",
      "iam:PutRolePolicy",
      "iam:TagRole",
      "iam:UntagRole",
      "iam:UpdateAssumeRolePolicy",
    ]

    resources = [
      "arn:aws:iam::${data.aws_caller_identity.current.account_id}:role/copilot-studio-rag-*",
    ]
  }
}

resource "aws_iam_role_policy" "terraform_role_management" {
  name   = "copilot-studio-rag-role-management"
  role   = aws_iam_role.github_terraform.id
  policy = data.aws_iam_policy_document.terraform_role_management.json
}

output "github_oidc_role_arn" {
  description = "IAM role ARN to configure as the AWS_OIDC_ROLE_ARN GitHub Actions variable."
  value       = aws_iam_role.github_terraform.arn
}
