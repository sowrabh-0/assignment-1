# CI/CD and GitHub OIDC

## Overview

The repository uses GitHub Actions for validation and Terraform operations.
AWS access uses OpenID Connect federation. No long-lived AWS access key is
stored in GitHub.

The workflow is defined in
[`.github/workflows/infrastructure.yml`](../.github/workflows/infrastructure.yml).

## Identity architecture

```mermaid
sequenceDiagram
    participant W as GitHub Actions job
    participant G as GitHub OIDC issuer
    participant S as AWS STS
    participant R as Terraform IAM role
    participant A as AWS APIs

    W->>G: Request signed job identity token
    G-->>W: OIDC JWT with audience and subject
    W->>S: AssumeRoleWithWebIdentity
    S->>R: Evaluate provider and trust conditions
    R-->>S: Allow matching workflow identity
    S-->>W: Temporary AWS credentials
    W->>A: Terraform operations
```

The workflow permission `id-token: write` permits the job to request a GitHub
OIDC token. It does not grant AWS access by itself.

## Bootstrap stack

[`bootstrap/main.tf`](../bootstrap/main.tf) creates:

- the GitHub OIDC provider using
  `https://token.actions.githubusercontent.com`;
- the `sts.amazonaws.com` audience;
- the Terraform execution role;
- the role trust policy;
- the explicitly approved deployment permissions.

Trust is restricted to the intended repository and approved pull-request,
`main`, and `dev` environment subject forms. The GitHub `dev` environment is
restricted to the main branch.

The role currently has AWS `PowerUserAccess` plus project-prefixed IAM role
management needed for Terraform to create and pass the application roles.
This is suitable for the approved learning deployment but should be replaced
with an evidence-derived least-privilege deployment policy before production
use.

## Why bootstrap has separate state

Application infrastructure and the identity used to deploy it have separate
Terraform state keys.

```text
Administrator credentials
        |
        v
OIDC bootstrap state and execution role
        |
        v
Application Terraform state and resources
```

If application state owned its own execution role, destroying the application
could remove the permissions required to finish or recover that operation.
Separating the bootstrap layer keeps that dependency direction explicit.

## Pull-request plan

Every pull request runs a plan-only job:

1. check out the pull-request commit;
2. install Python dependencies;
3. run the test suite;
4. build deterministic Lambda packages;
5. obtain temporary AWS credentials through OIDC;
6. verify Terraform formatting;
7. initialize the remote S3 backend with lock files;
8. validate Terraform;
9. create `tfplan`;
10. render `plan.txt`;
11. upload the plan, readable output, and Lambda ZIPs as a private artifact;
12. create or update a readable plan comment on the pull request.

Pull requests never apply or destroy infrastructure.

## Manual plan

Workflow dispatch with action `plan` follows the same validation, packaging, and
saved-plan process. The resulting run ID identifies the reviewed artifact for a
later apply.

## Exact-plan apply

```mermaid
flowchart LR
    Plan[Successful plan run]
    Review[Review plan text]
    Dispatch[Manual apply with plan run ID]
    Commit[Resolve plan run commit SHA]
    Artifact[Download saved tfplan and ZIPs]
    Apply[terraform apply tfplan]
    Cache[Invalidate CloudFront cache]

    Plan --> Review --> Dispatch --> Commit --> Artifact --> Apply --> Cache
```

The apply job:

1. requires a plan run ID;
2. resolves the exact commit SHA from that workflow run;
3. checks out that commit;
4. obtains temporary AWS credentials through OIDC;
5. initializes the same backend;
6. downloads the selected saved-plan artifact;
7. runs `terraform apply -auto-approve tfplan`;
8. invalidates `/*` in the deployed CloudFront distribution.

It does not create a replacement plan. This prevents the reviewed text and
executed change set from silently diverging.

Lambda ZIPs are included in the artifact because Terraform recorded their file
hashes while creating the plan. Rebuilding or omitting them during apply could
invalidate the exact-plan contract.

## Destroy

Manual action `destroy`:

1. creates a binary destroy plan;
2. renders it into the workflow summary;
3. uploads the saved destroy plan;
4. passes through the configured GitHub environment;
5. applies that same binary destroy plan.

The bootstrap stack is not part of the application destroy state.

## Concurrency and environment controls

Workflow concurrency groups serialize Terraform operations for an environment,
and `cancel-in-progress` is disabled so an active apply is not terminated by a
new run.

GitHub environments provide a second control boundary for apply and destroy.
OIDC trust and GitHub environment restrictions both must match.

Terraform's S3 lock file remains the final protection against two Terraform
writers modifying the same state at once.

## GitHub configuration

Non-sensitive deployment values are repository variables, including:

- AWS Region;
- OIDC role ARN;
- Terraform state bucket and key;
- project and environment;
- Bedrock model settings;
- TTL, budget amount, and alarm thresholds.

The budget alert email is stored as the encrypted
`TF_VAR_BUDGET_ALERT_EMAIL` GitHub secret. AWS credentials are not repository
secrets.

## Remote state

Both Terraform roots use the shared S3 backend with:

- encryption enabled;
- S3 state lock files enabled;
- S3 bucket versioning;
- distinct application and bootstrap object keys.

Backend configuration and populated `.auto.tfvars` files remain untracked.
Terraform state and saved plans must never be committed.

