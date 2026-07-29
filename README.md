# Amazon Bedrock RAG Chatbot

A minimal Terraform-managed chatbot that answers questions from curated official
Microsoft Copilot Studio documentation.

## Architecture

- Private, versioned, encrypted Amazon S3 bucket for knowledge documents
- Amazon Bedrock Knowledge Base backed by Amazon S3 Vectors
- S3-triggered ingestion Lambda
- API Gateway HTTP API and query Lambda using scoped `Retrieve` plus `Converse`
- DynamoDB conversation history with TTL and session-scoped history reads
- Minimal full-viewport chat frontend with recent sessions, served through
  CloudFront Origin Access Control from a private bucket
- CloudWatch alarms and an AWS Budget with SNS notification
- GitHub Actions deployment with AWS OIDC and saved Terraform plans

The assignment goal, approved plan, and current implementation context are in
[`your-brain/`](your-brain/).

## Prerequisites

- Terraform 1.10 or later
- AWS CLI credentials for local planning, or the bootstrapped GitHub OIDC role in CI
- An existing S3 state bucket that permits S3 lock-file objects
- Bedrock generation and embedding model access in the chosen Region
- An AWS Region where Bedrock Knowledge Bases and S3 Vectors are both available

For current local development, Terraform is pinned to the locally cached
`hashicorp/aws` provider version `6.54.0`. Run local schema checks without
initializing the remote backend:

```bash
python scripts/package_lambdas.py
terraform -chdir=terraform init -backend=false
terraform -chdir=terraform validate
```

The local provider mirror produces a Windows-only dependency lock checksum.
Before enabling pipeline provisioning, remove the temporary lock-file ignore,
generate checksums for both `windows_amd64` and `linux_amd64`, and commit
`.terraform.lock.hcl`.

## Required Terraform values

Copy `terraform/dev.tfvars.example` to an untracked
`terraform/dev.auto.tfvars`. The example contains the agreed Mumbai development
defaults. Replace `REPLACE_WITH_ALERT_EMAIL` with the address that should receive
budget notifications.

The selected development defaults are:

- Region: `ap-south-1` (Mumbai)
- Project/environment: `copilot-studio-rag` / `dev`
- Generation: Amazon Nova Lite through the APAC inference profile
  (`apac.amazon.nova-lite-v1:0`)
- Embeddings: Amazon Titan Text Embeddings V2, 1,024 dimensions
- Conversation TTL: 7 days
- Monthly budget: USD 25
- Alarms: 5% Lambda error rate, one API 5xx, or one DynamoDB throttle in 5 minutes

The AWS account ID is discovered by Terraform. The alert email and existing
shared state bucket remain deployment inputs.

Initialize the shared backend:

```bash
python scripts/package_lambdas.py
cd terraform
cp backend.hcl.example backend.hcl
terraform init -backend-config=backend.hcl
terraform validate
terraform plan -out=tfplan
```

The backend example already sets the key to
`assignment-1/dev/terraform.tfstate`, the Region to Mumbai, encryption, and S3
lock files. Only the existing shared state bucket name remains to be supplied.

## Knowledge documents

Curated source notes and their Bedrock metadata sidecars live in `documents/`.
Terraform uploads them beneath `documents/` in the knowledge bucket. S3 events
then invoke the ingestion Lambda, which starts an incremental Knowledge Base sync.

To add a source:

1. Add a supported document file to `documents/`.
2. Add `<filename>.metadata.json` with its canonical Microsoft Learn URL.
3. Apply the reviewed Terraform plan.

## Conversation history

The browser keeps a private list of the session IDs it created and can load the
latest 50 exchanges for the selected session through `GET /history`. The API
does not expose a global session list. DynamoDB history expires after seven days,
and starting a new chat creates a fresh unguessable session ID.

## Local tests

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python -m pytest
python scripts/package_lambdas.py
cd terraform
terraform init -backend=false
terraform validate
cd ..
terraform fmt -check -recursive
```

On Windows, after creating `.venv`, run the complete local check with:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\validate_local.ps1
```

## GitHub repository configuration

The repository is configured with these GitHub Actions variables:

- `AWS_OIDC_ROLE_ARN`
- `AWS_REGION`
- `TF_STATE_BUCKET`
- `TF_STATE_KEY`
- Every non-sensitive `TF_VAR_*` value shown in
  `.github/workflows/infrastructure.yml`

`TF_VAR_BUDGET_ALERT_EMAIL` is stored as a GitHub Actions secret. AWS
credentials are not stored as repository secrets; the workflow authenticates
through OIDC.

The OIDC provider and deployment role are managed separately in `bootstrap/`.
This keeps the CI identity outside the application state, so an application
destroy cannot delete the role executing it. Initialize it with a separate state
key:

```bash
cd bootstrap
cp backend.hcl.example backend.hcl
terraform init -backend-config=backend.hcl
terraform plan -out=bootstrap.tfplan
terraform apply bootstrap.tfplan
```

The role trusts only pull requests, the `main` branch, and the `dev` deployment
environment of `sowrabh-0/assignment-1`, using GitHub's immutable owner and
repository IDs in the OIDC subject. The GitHub `dev` environment is restricted
to `main`. The role has AWS `PowerUserAccess`, plus project-role IAM management
restricted to role names matching `copilot-studio-rag-*`.

Pull requests produce a readable plan comment and a private saved-plan artifact.
Manual apply requires the workflow run ID containing the reviewed artifact and
applies that saved file without creating a replacement plan. After a successful
apply, the workflow invalidates the frontend CloudFront cache so matching HTML,
CSS, and JavaScript versions become visible together.

## IAM scope

The query path uses `bedrock:Retrieve` and `bedrock:InvokeModel` instead of
`RetrieveAndGenerate`, allowing both permissions to be scoped to the exact
Knowledge Base and foundation model ARNs. No Lambda identity policy uses wildcard
actions or a global wildcard resource.

## Deployment note

Deploying creates billable Bedrock, S3 Vectors, Lambda, CloudFront, and related
resources. Confirm the monthly budget and alert subscription before applying.
