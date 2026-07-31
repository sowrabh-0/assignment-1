# Reviewer Guide

## Review objective

Confirm that the repository satisfies the intended minimal Bedrock RAG
architecture without hidden public storage, wildcard Lambda permissions,
unreviewed infrastructure application, or unsupported-answer fabrication.

## Recommended review order

1. Read [Architecture](architecture.md) for system boundaries.
2. Read [Runtime flows](runtime-flows.md) for behavior.
3. Inspect the Lambda handlers.
4. Inspect Terraform storage, IAM, API, and Knowledge Base resources.
5. Inspect the GitHub Actions exact-plan workflow.
6. Read [Security and operations](security-and-operations.md) for accepted
   limitations.
7. Run the local checks and review a Terraform plan.

## Requirement traceability

| Capability | Implementation |
| --- | --- |
| Private, versioned, encrypted knowledge storage | [`terraform/storage.tf`](../terraform/storage.tf) |
| Bedrock Knowledge Base and vector store | [`terraform/knowledge_base.tf`](../terraform/knowledge_base.tf) |
| Curated source upload | [`terraform/documents.tf`](../terraform/documents.tf), [`documents/`](../documents/) |
| Automatic ingestion | [`terraform/lambdas.tf`](../terraform/lambdas.tf), [ingestion handler](../app/lambdas/ingestion/handler.py) |
| Grounded answers and citations | [query handler](../app/lambdas/query/handler.py) |
| HTTP API | [`terraform/api.tf`](../terraform/api.tf) |
| SSM-provided identifiers | [`terraform/knowledge_base.tf`](../terraform/knowledge_base.tf), [`terraform/lambdas.tf`](../terraform/lambdas.tf) |
| Session history and TTL | [`terraform/storage.tf`](../terraform/storage.tf), [query handler](../app/lambdas/query/handler.py) |
| Private frontend through CloudFront | [`terraform/frontend.tf`](../terraform/frontend.tf), [`app/frontend/`](../app/frontend/) |
| Scoped Lambda IAM | [`terraform/lambdas.tf`](../terraform/lambdas.tf) |
| Required alarms | [`terraform/monitoring.tf`](../terraform/monitoring.tf) |
| Budget and SNS | [`terraform/budget.tf`](../terraform/budget.tf) |
| Remote state and locking | Backend examples and workflow initialization |
| GitHub OIDC | [`bootstrap/main.tf`](../bootstrap/main.tf) |
| Plan/apply/destroy pipeline | [workflow](../.github/workflows/infrastructure.yml) |
| Reviewable PR plan | Workflow PR comment and artifact steps |
| Exact reviewed-plan apply | Workflow apply job |
| Required deployment outputs | [`terraform/outputs.tf`](../terraform/outputs.tf) |

## Local verification

Create a virtual environment and install development requirements:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
```

Run tests and deterministic packaging:

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python scripts\package_lambdas.py
```

Run Terraform checks:

```powershell
terraform fmt -check -recursive
terraform -chdir=terraform init -backend=false
terraform -chdir=terraform validate
```

The full helper is:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\validate_local.ps1
```

Provider initialization may require network access or the configured local
provider cache.

## Terraform plan review

Before applying, review:

- create, update, replacement, and destruction counts;
- S3 bucket replacement or deletion;
- DynamoDB replacement or deletion;
- Knowledge Base and data-source replacement;
- IAM actions, resources, principals, and trust conditions;
- any new wildcard permission;
- any always-on or provisioned-cost service;
- Lambda package hashes;
- frontend asset changes;
- budget threshold and notification destination.

A short plan is not automatically safe, and a large plan is not automatically
unsafe. Resource replacement and permission expansion deserve the most
attention.

## How the implemented behavior is verified

### You might be thinking: How are answers kept grounded?

The query Lambda retrieves up to five relevant Knowledge Base chunks and gives
only those excerpts to Nova Lite. Its prompt requires the model to identify the
source numbers that directly support the answer. Lambda then maps those numbers
to official HTTPS Microsoft Learn URLs from retrieval metadata. The model does
not create the citation URLs.

This behavior is covered by the query-handler tests for grounded generation,
citation mapping, and source selection.

### You might be thinking: What happens when the documentation has no answer?

If retrieval returns no chunks, Lambda responds that the available Copilot
Studio documentation does not provide enough information and returns no
citations. When chunks exist but do not support an answer, the prompt allows the
model to return `SOURCES: NONE`, preventing unrelated retrieved pages from being
presented as evidence.

The test suite covers both the no-result fallback and unsupported citation
behavior.

### You might be thinking: How does conversation history work?

Every successful exchange is stored as one DynamoDB item. The session ID is the
partition key, and a timestamp plus UUID is the sort key. History requests query
only the supplied session partition, return at most 50 exchanges in
chronological order, and exclude records whose TTL is already expired. A new
browser session ID therefore begins with empty history.

### You might be thinking: How do document updates reach the chatbot?

Terraform uploads curated source files to the private knowledge bucket. Object
create and remove events under `documents/` invoke the ingestion Lambda, which
starts a Bedrock Knowledge Base ingestion job. Bedrock then reads the current
documents, creates embeddings, and updates the S3 Vectors index.

### You might be thinking: How is the frontend kept private and current?

CloudFront serves the frontend over HTTPS and uses Origin Access Control to read
the private S3 bucket. Anonymous direct S3 access is blocked. Terraform renders
the API URL into the frontend configuration, and the apply workflow invalidates
the CloudFront cache after a successful deployment so matching asset versions
are served together.

### You might be thinking: What monitoring and cost controls exist?

CloudWatch alarms monitor both Lambda error rates, API Gateway 5xx responses,
and DynamoDB throttling. A monthly AWS Budget publishes an actual-spend
notification through SNS to the confirmed email subscription. The budget is an
alert and does not automatically stop AWS resources.

## You might be thinking about security

### Can an unauthenticated caller use the API?

Yes. This is an accepted limitation of the base implementation. CORS limits
normal browser access to the deployed frontend origin, but it does not
authenticate direct HTTP clients.

### Is a session ID authentication?

No. It is a client-generated key used to group conversation records. It does not
prove user identity or ownership.

### Are AWS access keys stored in GitHub?

No. GitHub Actions uses OIDC to exchange a signed workflow identity token for
short-lived AWS credentials.

### Can the browser read either S3 bucket directly?

No. The frontend bucket is read through CloudFront OAC, and the knowledge bucket
is read by the Bedrock service role. Both buckets block public access.

### Do the Lambda roles contain wildcard actions?

No. Their policies list the individual Bedrock, DynamoDB, and CloudWatch Logs
actions required by each function. Repository-contract tests enforce this
rule.

### Is the GitHub deployment role fully least privilege?

Not yet. The workload roles are tightly scoped, but the deployment role has the
explicitly approved `PowerUserAccess` policy plus restricted management of
project-prefixed IAM roles. It should be reduced before production use.

### Does the AWS Budget prevent overspending?

No. AWS billing data and budget notifications are delayed. The budget provides
awareness but is not a hard spending limit.

### Is ingestion guaranteed exactly once?

No. S3 event delivery is at least once, and the minimal ingestion path has no
queue or dead-letter queue. The Lambda raises Bedrock errors so asynchronous
retries can occur.

## Pull-request acceptance checklist

- [ ] Documentation matches the proposed architecture.
- [ ] Tests pass.
- [ ] Terraform formatting and validation pass.
- [ ] The PR contains a readable Terraform plan.
- [ ] No credentials, state, backend configuration, or saved plan are committed.
- [ ] IAM permissions did not become broader without explanation.
- [ ] Replacement and deletion operations are understood.
- [ ] New cost-bearing resources are justified.
- [ ] Application changes include appropriate tests.
- [ ] The selected apply run will use the reviewed plan artifact and commit.
