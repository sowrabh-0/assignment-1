# Plan: Amazon Bedrock RAG Chatbot for Copilot Studio Documentation

## 1. Objective

Build a minimal chatbot on AWS that answers questions using official Microsoft
Copilot Studio documentation.

The implementation must provide:

- A private, versioned, encrypted S3 bucket for source documents.
- An Amazon Bedrock Knowledge Base connected to that bucket and a vector store.
- Automatic Knowledge Base synchronization when documents change in S3.
- A Lambda function that calls Bedrock and returns answers with citations.
- An API Gateway HTTP API.
- Model and Knowledge Base identifiers supplied through SSM Parameter Store.
- DynamoDB conversation history by session ID with TTL.
- A minimal private-S3 frontend served through CloudFront.
- Least-privilege Lambda IAM roles without wildcard permissions.
- The required CloudWatch alarms and AWS Budget notification.
- Terraform deployment through GitHub Actions using OIDC and reviewed plan
  artifacts.
- Terraform outputs for the API invoke URL and CloudFront domain.

## 2. Required inputs

Do not invent these values. Confirm them before deployment:

- AWS account ID.
- AWS Region.
- Existing shared Terraform-state S3 bucket and state key.
- State-locking method already used with that shared bucket.
- Existing GitHub Actions OIDC IAM role ARN.
- Bedrock generation model ID available in the selected Region.
- Bedrock embedding model ID available in the selected Region.
- Monthly AWS Budget amount.
- Email address or SNS subscription endpoint for alerts.
- Project and environment names.

## 3. Documentation source

Use a small, curated collection of official English-language Microsoft Copilot
Studio documentation. Start with:

- [Copilot Studio documentation](https://learn.microsoft.com/en-us/microsoft-copilot-studio/)
- [Copilot Studio overview](https://learn.microsoft.com/en-us/microsoft-copilot-studio/fundamentals-what-is-copilot-studio)
- [Copilot Studio implementation guidance](https://learn.microsoft.com/en-us/microsoft-copilot-studio/guidance/)
- [Write agent instructions](https://learn.microsoft.com/en-us/microsoft-copilot-studio/authoring-instructions)
- Relevant official pages covering topics, knowledge sources, tools, testing,
  publishing, security, and analytics.

Download only the selected pages and save them as UTF-8 Markdown, HTML, text, or
PDF files supported by Bedrock. Store each canonical Microsoft Learn URL in the
document or its Bedrock metadata so citations can link to the official source.

Document acquisition is a preparation step. Automatically monitoring or crawling
Microsoft Learn is outside this plan. The required automation begins after a
document is added, changed, or deleted in S3.

## 4. Minimal architecture

```text
Official Copilot Studio documents
              |
              v
Private versioned S3 knowledge bucket
              |
        S3 object event
              |
              v
       Ingestion Lambda
              |
       StartIngestionJob
              |
              v
Bedrock Knowledge Base -> vector store

Browser -> CloudFront -> private frontend S3
Browser -> API Gateway HTTP API -> Query Lambda
                                      |      |
                                      |      +-> DynamoDB history
                                      +-> Bedrock Retrieve + Converse
```

Use Amazon S3 Vectors as the vector store. It is directly supported by Bedrock
Knowledge Bases and the AWS Terraform provider and avoids an always-on OpenSearch
Serverless collection. Its usage cost must still be considered when setting the
required AWS Budget.

## 5. Repository layout

```text
.
|-- app/
|   |-- frontend/
|   `-- lambdas/
|       |-- ingestion/
|       `-- query/
|-- documents/
|-- tests/
|-- terraform/
|   |-- main.tf
|   |-- variables.tf
|   |-- outputs.tf
|   |-- versions.tf
|   |-- storage.tf
|   |-- knowledge_base.tf
|   |-- lambdas.tf
|   |-- api.tf
|   |-- frontend.tf
|   |-- iam.tf
|   |-- monitoring.tf
|   |-- budget.tf
|   `-- backend.hcl.example
`-- .github/workflows/
    `-- infrastructure.yml
```

The exact Terraform file split may change without changing the architecture.

## 6. Implementation steps

### Step 1: Terraform foundation

- Pin the Terraform and AWS provider versions.
- Configure the AWS provider from variables.
- Configure remote state in the existing shared S3 bucket.
- Enable the locking method confirmed for that shared backend.
- During local-only development, use the cached provider and do not commit the
  Windows-only lock file. Before enabling the Linux GitHub pipeline, generate
  Windows and Linux checksums and commit `.terraform.lock.hcl`.
- Do not commit local state, saved plans, credentials, or populated backend files.

### Step 2: Knowledge document storage

Create an S3 bucket with:

- Block Public Access enabled.
- Versioning enabled.
- Default server-side encryption enabled.
- No public bucket policy or ACL.

Upload the curated Copilot Studio documents under a `documents/` prefix.

### Step 3: Bedrock Knowledge Base

- Create the selected vector store.
- Create the vector index required by the selected embedding model.
- Create a Bedrock Knowledge Base.
- Create an S3 data source restricted to the knowledge bucket's `documents/`
  prefix.
- Configure a standard chunking strategy.
- Run the initial ingestion after documents are uploaded.
- Confirm the selected generation and embedding models are enabled in the chosen
  Region.

### Step 4: SSM parameters

- Store the selected generation model ID in a namespaced SSM parameter.
- Store the generated Knowledge Base ID in a namespaced SSM parameter.
- Supply the parameter values to the query Lambda environment during Terraform
  deployment.
- Do not include model or Knowledge Base IDs as application-code defaults.

### Step 5: Automatic ingestion

- Configure the knowledge S3 bucket to invoke an ingestion Lambda for object
  create, update, and delete events under `documents/`.
- The Lambda calls Bedrock `StartIngestionJob` for the configured Knowledge Base
  and data source.
- Handle the case where an ingestion job is already running without treating the
  event as successfully synchronized.
- Log the ingestion job identifier and errors.

This is a direct S3-to-Lambda path. No queue, DLQ, scheduled crawler, or additional
ingestion service is included.

### Step 6: Query Lambda and DynamoDB

Create a DynamoDB table with:

- `session_id` as the partition key.
- A sort key such as `created_at`.
- An `expires_at` TTL attribute.
- Server-side encryption.

Implement a query Lambda that:

1. Accepts a session ID and user message.
2. Validates that both values are present and within defined size limits.
3. Calls Bedrock `Retrieve` for grounded source chunks.
4. Calls Bedrock `Converse` with only those chunks as context.
5. Returns the generated answer and source citations.
6. Stores the user message and assistant response with the session ID and an
   expiry timestamp.
7. Returns safe error responses without stack traces.

Use a configurable retention period for TTL. Do not add unrelated session,
analytics, or user-profile features.

### Step 7: API Gateway

- Create an API Gateway HTTP API.
- Add `POST /chat`.
- Integrate the route with the query Lambda.
- Configure CORS only for the frontend origin required by the deployed solution.
- Enable the minimum logging needed to monitor errors.

Request:

```json
{
  "sessionId": "client-generated-session-id",
  "message": "How do I add knowledge to an agent?"
}
```

Response:

```json
{
  "answer": "Answer grounded in the documentation",
  "citations": [
    {
      "title": "Source title",
      "url": "https://learn.microsoft.com/..."
    }
  ]
}
```

### Step 8: Minimal frontend and CloudFront

- Create a separate private S3 bucket for the frontend.
- Build a minimal HTML, CSS, and JavaScript chat interface.
- Let the user enter a message and retain a generated session ID in the browser.
- Display the answer and clickable citations.
- Display basic loading and error states.
- Configure CloudFront with the private frontend bucket as its origin.
- Use Origin Access Control so the frontend bucket is not publicly readable.
- Configure HTTPS redirect and `index.html` as the default root object.

The browser calls the API Gateway invoke URL. API proxying through CloudFront is
not included.

### Step 9: Least-privilege IAM

Create separate roles for the two Lambda functions.

The query Lambda role receives only:

- The specific Bedrock retrieval/generation actions required by the selected
  approach.
- Write actions for the conversation-history table.
- Write access to its own CloudWatch log group.

The ingestion Lambda role receives only:

- The Bedrock action needed to start/check ingestion for the selected Knowledge
  Base and data source.
- Write access to its own CloudWatch log group.

The Bedrock Knowledge Base service role receives only:

- Read access to the knowledge bucket's `documents/` prefix.
- Access to the selected embedding model.
- Access required by the selected vector store.

Rules:

- Do not use `"Action": "*"`.
- Do not use service wildcards such as `"bedrock:*"` or `"s3:*"`.
- Scope resource ARNs wherever the AWS action supports resource-level
  permissions.
- If an AWS action requires `"Resource": "*"`, identify and document that
  exception before implementation instead of silently adding it.

### Step 10: Monitoring and budget

Create exactly the required CloudWatch alarms:

- Lambda error rate for each Lambda.
- API Gateway HTTP API 5xx rate.
- DynamoDB throttled requests.

Create:

- One SNS topic for the AWS Budget alert.
- One monthly AWS Cost Budget.
- An alert at the confirmed monthly threshold.
- The required SNS topic policy and subscription.

Additional alarms or monitoring services are outside the base plan.

### Step 11: Terraform outputs

Provide at least:

```hcl
output "api_gateway_invoke_url" {
  value = aws_apigatewayv2_stage.default.invoke_url
}

output "cloudfront_domain_name" {
  value = aws_cloudfront_distribution.frontend.domain_name
}
```

## 7. GitHub Actions pipeline

Use the existing IAM role and GitHub OIDC. Do not store AWS access keys in GitHub.

### Pull requests

On a pull request:

1. Check out the pull request commit.
2. Authenticate to AWS through OIDC.
3. Run `terraform fmt -check`.
4. Run `terraform init`.
5. Run `terraform validate`.
6. Run `terraform plan -out=tfplan`.
7. Render the plan with `terraform show -no-color tfplan`.
8. Post or update the readable plan in a pull-request comment.
9. Upload `tfplan` as a private workflow artifact.

Pull requests run plan only. They must never apply or destroy infrastructure.

### Manual actions

Expose a workflow-dispatch action with `plan`, `apply`, and `destroy`.

- `plan` creates a saved Terraform plan and reviewable output.
- `apply` downloads the selected reviewed `tfplan` artifact and runs
  `terraform apply tfplan`.
- `apply` must not create a replacement plan.
- `destroy` creates a destroy plan, makes it reviewable, and applies that same
  destroy plan after approval.

Use workflow concurrency so two apply/destroy operations cannot modify the same
environment simultaneously.

## 8. Verification

Run only the tests needed to prove the requirements:

1. `terraform fmt -check` and `terraform validate` pass.
2. Both S3 buckets reject public access.
3. The knowledge bucket has versioning and encryption enabled.
4. Uploading or changing a document invokes the ingestion Lambda and starts a
   Bedrock ingestion job.
5. A known Copilot Studio question returns an answer with an official citation.
6. Two messages using the same session ID are stored in DynamoDB.
7. DynamoDB records contain a valid TTL value.
8. The CloudFront page loads and can call the HTTP API.
9. Lambda policies contain no wildcard actions or service-action wildcards.
10. The three required CloudWatch alarm types exist.
11. The monthly AWS Budget publishes to the configured SNS topic.
12. A pull request receives readable plan output.
13. A manual apply uses the exact saved plan artifact.
14. Terraform outputs the API invoke URL and CloudFront domain.

## 9. Implementation order

1. Confirm all required inputs.
2. Configure Terraform remote state and GitHub OIDC.
3. Create the knowledge bucket and upload the curated documents.
4. Create the vector store, Knowledge Base, and initial ingestion.
5. Add SSM parameters and automatic ingestion Lambda.
6. Build DynamoDB, query Lambda, and API Gateway.
7. Build the minimal frontend and CloudFront distribution.
8. Add scoped IAM policies, the required alarms, SNS, and AWS Budget.
9. Complete the GitHub Actions plan/apply/destroy workflow.
10. Run the verification checklist.

## 10. Requirement traceability

| Requirement from `goal.md` | Plan section |
| --- | --- |
| Private, versioned, encrypted document bucket | Step 2 |
| Bedrock Knowledge Base and vector store | Step 3 |
| Query Lambda with citations | Step 6 |
| Automatic S3-triggered synchronization | Step 5 |
| HTTP API and SSM-provided IDs | Steps 4 and 7 |
| DynamoDB session history with TTL | Step 6 |
| Minimal private-S3 frontend through CloudFront | Step 8 |
| Least-privilege Lambda IAM | Step 9 |
| Required CloudWatch alarms | Step 10 |
| AWS Budget with SNS alert | Step 10 |
| Required Terraform outputs | Step 11 |
| Remote state and locking | Step 1 |
| GitHub OIDC without stored keys | Section 7 |
| Manual plan/apply/destroy | Section 7 |
| Automatic PR plan | Section 7 |
| Reviewable PR plan output | Section 7 |
| Apply exact reviewed plan | Section 7 |

## 11. Primary references

- [Microsoft Copilot Studio documentation](https://learn.microsoft.com/en-us/microsoft-copilot-studio/)
- [Amazon Bedrock S3 data source](https://docs.aws.amazon.com/bedrock/latest/userguide/s3-data-source-connector.html)
- [Amazon Bedrock Knowledge Base synchronization](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-data-source-sync-ingest.html)
- [Amazon Bedrock retrieval](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-how-retrieval.html)
- [Amazon Bedrock Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html)
- [GitHub Actions OIDC with AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)
- [Terraform saved plan mode](https://developer.hashicorp.com/terraform/cli/commands/plan#saved-plan-mode)
