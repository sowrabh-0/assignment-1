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

## Functional verification

### Grounded answer

Ask a question clearly covered by one source document. Verify:

- the response is relevant;
- at least one citation is returned;
- every citation is an official HTTPS Microsoft Learn URL;
- the cited page supports the answer.

### Unsupported answer

Ask a question outside the curated documentation. Verify:

- the response states that documentation is insufficient;
- no unrelated citation is returned;
- the model does not invent a procedure.

### Session history

Use one session ID for two questions. Verify:

- two DynamoDB items exist in the partition;
- the API returns exchanges chronologically;
- each item has a numeric future `expires_at`;
- a fresh session returns empty history.

### Ingestion

Change a curated source through a reviewed Terraform plan. Verify:

- the S3 object changes;
- the ingestion Lambda runs;
- Bedrock starts and completes an ingestion job;
- document failure count is zero;
- retrieval can find the new content.

### Frontend

Verify:

- CloudFront returns HTTP 200;
- direct anonymous S3 access is rejected;
- browser API requests use the generated configuration;
- recent sessions are browser-local;
- the page has no document-level scrolling on desktop and mobile viewports.

### Monitoring and cost

Verify:

- both Lambda error-rate alarms exist;
- API 5xx and DynamoDB throttle alarms exist;
- alarms are dimensioned to the deployed resources;
- the monthly budget points to the SNS topic;
- the email subscription is confirmed.

## Security questions reviewers should ask

1. Can an unauthenticated caller use the API? **Yes; this is an accepted
   limitation of the base implementation.**
2. Is a session ID authentication? **No.**
3. Are AWS keys stored in GitHub? **No; GitHub uses OIDC.**
4. Can the browser read S3 directly? **No; CloudFront OAC reads the private
   frontend bucket.**
5. Do Lambda roles contain wildcard actions? **They should not; tests enforce
   this contract.**
6. Is the deployment role least privilege? **Not fully; PowerUserAccess was
   explicitly accepted for the learning deployment.**
7. Does a budget stop spending? **No; it sends a delayed alert.**
8. Is ingestion guaranteed exactly once? **No; S3 event delivery is
   at-least-once and the base path has no queue.**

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

