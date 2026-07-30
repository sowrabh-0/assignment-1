# Working Context

## Project

Build a minimal Amazon Bedrock RAG chatbot that answers questions from official
Microsoft Copilot Studio documentation.

The authoritative project files are:

- `your-brain/goal.md`: original assignment requirements.
- `your-brain/plan.md`: approved, trimmed implementation plan.
- `your-brain/your-brain.md`: current implementation context and decisions.

## Confirmed scope

- Terraform-managed AWS infrastructure.
- Private, versioned, encrypted S3 knowledge bucket.
- Bedrock Knowledge Base with an S3 data source and vector store.
- Amazon S3 Vectors selected as the vector store for lower-cost, minimal
  infrastructure.
- Direct S3 event to ingestion Lambda for automatic Knowledge Base sync.
- Query Lambda using scoped `Retrieve` plus Bedrock `Converse` and returning
  citations.
- API Gateway HTTP API.
- Model ID and Knowledge Base ID stored in SSM and supplied at deployment.
- DynamoDB session history with TTL.
- Minimal, fixed-viewport private-S3 frontend served through CloudFront.
- Browser-local recent-session navigation and session-scoped history loading;
  no global session enumeration.
- Least-privilege Lambda roles without wildcard actions.
- Required CloudWatch alarms.
- Monthly AWS Budget with SNS alert.
- GitHub Actions OIDC using a separately bootstrapped AWS IAM role.
- Manual plan/apply/destroy and automatic pull-request plans.
- Apply the exact reviewed saved-plan artifact.

## Explicitly excluded from the base implementation

- Automated Microsoft Learn crawling or scheduled source refresh.
- SQS or DLQ ingestion layer.
- Customer-managed KMS keys unless later requested.
- CloudFront proxying of API Gateway.
- User authentication.
- WAF.
- Additional alarms beyond the assignment requirements.
- Analytics or user-profile features.

## Source material

Use a small, manually curated collection of official pages under:

`https://learn.microsoft.com/en-us/microsoft-copilot-studio/`

Documents will be placed in `documents/` and later uploaded to the knowledge
bucket. Each document must preserve its canonical Microsoft Learn URL for
citations.

## Repository

- Local branch: `main`
- Remote: `https://github.com/sowrabh-0/assignment-1.git`

## Confirmed development values

- AWS Region: `ap-south-1` (Mumbai).
- Project/environment: `copilot-studio-rag` / `dev`.
- Generation model: Amazon Nova Lite through the APAC system-defined inference
  profile, `apac.amazon.nova-lite-v1:0`.
- Embedding model: Amazon Titan Text Embeddings V2,
  `arn:aws:bedrock:ap-south-1::foundation-model/amazon.titan-embed-text-v2:0`.
- Embedding dimension: 1,024.
- Conversation-history TTL: 7 days.
- Lambda error-rate alarm: 5% in a 5-minute period.
- API Gateway 5xx alarm: 1 response in a 5-minute period.
- DynamoDB throttle alarm: 1 event in a 5-minute period.
- Monthly budget: USD 25.
- Terraform state key: `assignment-1/dev/terraform.tfstate`.
- Backend Region: `ap-south-1`; encryption and S3 lock files enabled.

Terraform discovers the AWS account ID from the active credentials. Do not store
credentials, account secrets, or Terraform state in this folder.

## Current status

- Repository initialized locally.
- Remote `origin` configured.
- Original goal reviewed.
- Minimal implementation plan approved.
- Amazon S3 Vectors selected after verification against current AWS and Terraform
  provider documentation.
- Local Terraform development uses the cached AWS provider `6.54.0`. Lambda ZIPs
  are built by `scripts/package_lambdas.py`, so no additional provider is needed
  for packaging.
- Terraform infrastructure implemented for storage, S3 Vectors, Bedrock Knowledge
  Base, SSM, Lambdas, DynamoDB, API Gateway, CloudFront, IAM, alarms, SNS, and
  budget.
- Query and ingestion Lambda handlers implemented.
- Minimal frontend implemented.
- The frontend uses a restrained green-and-neutral full-viewport layout with
  internal message/history scrolling, responsive mobile navigation, prompt
  suggestions, auto-growing composition, and no document-level scrolling.
- `GET /history` returns the latest 50 non-expired exchanges for a validated
  session ID. The browser stores only its own recent session IDs and can create
  or revisit chats without exposing a cross-user session index.
- Nine curated Copilot Studio source notes and metadata sidecars added, covering
  overview, instructions, implementation guidance, knowledge sources, topics,
  system topics, tools/actions, agent flows, publishing, and authentication.
- GitHub Actions plan/apply/destroy workflow implemented with OIDC and exact saved
  plan application.
- Lambda and repository-contract tests cover request validation, grounded
  retrieval/generation, citation mapping, no-result fallback, ingestion events,
  document metadata, IAM wildcard constraints, and required outputs.
- Workflow-contract tests verify automatic pull-request plans, all three manual
  actions, readable plan retention, and exact saved-plan application.
- Sixteen local tests pass.
- `terraform/dev.auto.tfvars` is present locally with no replacement
  placeholders, and the local AWS CLI session was successfully authenticated.
- The dedicated Terraform-state bucket is
  `assignment-1-tfstate-309881387546-ap-south-1`. It is in Mumbai with
  versioning, AES-256 server-side encryption, and all S3 public-access blocks
  enabled.
- The ignored local `terraform/backend.hcl` points to that bucket and uses
  `assignment-1/dev/terraform.tfstate` with S3 lock files.
- The infrastructure is deployed in Mumbai. The live endpoints are:
  - API: `https://8u7bbqxci0.execute-api.ap-south-1.amazonaws.com/`
  - Frontend: `https://de1i8612qmmsa.cloudfront.net/`
- The S3 Vectors index declares `AMAZON_BEDROCK_TEXT` and
  `AMAZON_BEDROCK_METADATA` as non-filterable, as required for Bedrock-generated
  chunk content and metadata.
- The data source is replaced with its Knowledge Base to avoid retaining an
  invalid data-source ID when the Knowledge Base changes.
- The Knowledge Base ingestion completed with all nine documents indexed and
  zero failures.
- Generation uses the active APAC Nova Lite inference profile. The query role is
  scoped to the exact profile ARN and its six APAC destination foundation-model
  ARNs.
- Live verification passed: CloudFront returned HTTP 200, two API requests
  returned grounded answers with official Microsoft Learn citations, DynamoDB
  stored both exchanges with TTL timestamps, and TTL is enabled on
  `expires_at`.
- Answer-quality verification passed for the three reported questions. Each
  answer now returns only the directly selected official citation, unsupported
  answers return no unrelated citations, and ambiguous questions receive the
  closest grounded interpretation.
- GitHub Actions reads the unchanged budget email from the encrypted
  `TF_VAR_BUDGET_ALERT_EMAIL` repository secret. All required repository
  variables are configured.
- The GitHub OIDC provider and
  `arn:aws:iam::309881387546:role/copilot-studio-rag-github-terraform` role are
  deployed from the separate `bootstrap/` Terraform state. Trust is restricted
  to pull requests, `main`, and the `dev` deployment environment for
  `sowrabh-0/assignment-1`, using the immutable GitHub owner ID `310095412` and
  repository ID `1314782584` present in the account's OIDC subject format. The
  GitHub `dev` environment is restricted to `main`. The explicitly approved
  `PowerUserAccess` policy is attached, while supplemental IAM role management
  is restricted to `copilot-studio-rag-*`.
- The workflow's pip cache explicitly uses `requirements-dev.txt`, matching the
  repository's dependency-file name.
- GitHub Actions plan run `30441464742` completed successfully end to end:
  repository checkout, Python setup, all tests, OIDC credential exchange,
  Terraform initialization and validation, saved-plan creation, and artifact
  upload all passed.
- The frontend/history update has 22 passing tests and valid JavaScript and
  Terraform. Desktop rendering was visually inspected; a 390-by-844 emulated
  viewport reports document and component widths constrained to the viewport
  with no document-level overflow.
- Lambda packaging normalizes source line endings before ZIP creation so Windows
  and Linux plans do not report updates for unchanged Lambda code.
- Saved-plan artifacts include both generated Lambda ZIPs because Terraform
  evaluates their file hashes during exact-plan apply. An initial apply exposed
  this contract gap after safely completing some in-place changes; a fresh plan
  from that state completed the remaining route, permission, and Lambda update.
- Successful applies invalidate the frontend CloudFront distribution using its
  Terraform output so browsers do not receive mixed cached asset versions.
- Terraform normalizes frontend text assets to LF for both S3 content and ETags,
  preventing Windows and Linux from producing different frontend plans.
- The frontend/history deployment completed through exact saved-plan apply run
  `30447191275`. Cache invalidation and cross-platform frontend normalization
  completed through runs `30447905837` and `30537344210`.
- Live validation passed: a fresh session returned empty history, a Copilot
  Studio exchange was stored and returned by `GET /history`, CloudFront served
  the matching new HTML/CSS/JavaScript, the recent-session UI initialized
  without runtime exceptions, and the final Terraform refresh plan reported no
  changes.
- The budget SNS email subscription is confirmed, and all four deployed
  CloudWatch alarms report `OK`.
- The final Terraform refresh plan reports no changes.
- Terraform formatting, Python compilation, JavaScript syntax, JSON metadata, and
  workflow YAML syntax checks pass.
- Local Terraform initialization uses the cached AWS provider `6.54.0` with
  `-backend=false`; full provider-schema validation passes.
- Query processing was changed from `RetrieveAndGenerate` to `Retrieve` plus
  `Converse` so the Lambda IAM policy can scope both Bedrock permissions to exact
  resource ARNs and avoid `Resource: "*"`.
- The locally generated dependency lock contains only a Windows checksum and is
  intentionally ignored. CI installs the explicitly pinned AWS provider
  `6.54.0`; generating and committing both `windows_amd64` and `linux_amd64`
  checksums remains optional supply-chain hardening.

## Context maintenance

Update this file when:

- A material architecture decision changes.
- A required deployment value is confirmed.
- A major implementation phase is completed.
- Validation exposes an unresolved blocker.

Do not store credentials, tokens, account secrets, or Terraform state here.
