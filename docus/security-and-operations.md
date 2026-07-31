# Security and Operations

## Security controls implemented

### Data storage

- Both application buckets have all S3 Block Public Access settings enabled.
- Both buckets use default server-side AES-256 encryption.
- The knowledge bucket uses versioning.
- DynamoDB server-side encryption is enabled.
- Conversation records receive a seven-day TTL by default.

### Identity and access

- GitHub uses short-lived OIDC credentials instead of AWS access keys.
- Query and ingestion Lambdas use separate execution roles.
- Lambda identity policies contain no wildcard actions.
- Bedrock, DynamoDB, S3, vector-index, and log permissions are scoped to
  specific resources wherever supported.
- Lambda invocation policies restrict API Gateway routes and the source S3
  bucket.
- The frontend bucket permits only the configured CloudFront distribution.

### Application behavior

- Input size and session ID format are validated.
- Unsupported questions can return an explicit insufficient-documentation
  response.
- Citation URLs come from retrieval metadata, not free-form model output.
- Retrieved source text is treated as untrusted instructions in the grounding
  prompt.
- API errors return a request ID rather than an internal stack trace.
- The API exposes no global session enumeration endpoint.

## Known security limitations

### No user authentication

The API has no Cognito, JWT authorizer, API key, or corporate identity
integration. A session ID groups records but does not establish identity or
ownership.

CORS permits the CloudFront origin in normal browsers, but direct HTTP clients
are not authenticated by CORS. Anyone who can reach the endpoint can submit
requests, and a caller who knows another valid session ID may request its
history.

Before non-demo use:

1. add an identity provider and API token validation;
2. associate history with the authenticated subject;
3. enforce authorization on every history query;
4. add per-user or per-tenant throttles and quotas.

### No WAF or abuse-control layer

There is no AWS WAF, bot control, application quota, or hard model-spend limit.
This matters because every valid public request can consume Bedrock inference.

### No ingestion queue or DLQ

The S3-to-Lambda path relies on asynchronous retries and logging. It has no
durable queue, dead-letter queue, redrive process, or alarm specifically for
failed Knowledge Base jobs.

### Deployment role breadth

The GitHub Terraform role has PowerUserAccess by explicit project decision.
Workload roles are narrowly scoped, but the pipeline role should be reduced
before production deployment.

### Service-managed encryption keys

The base implementation uses service-managed encryption rather than
customer-managed KMS keys. Organizations requiring independent key control,
custom key policies, or compliance separation should add KMS resources and
permissions.

## Observability

### Logs

Each Lambda has a dedicated CloudWatch log group with 14-day retention.

The ingestion function logs:

- whether relevant S3 records were present;
- changed object keys;
- the Bedrock ingestion job ID;
- AWS error context.

The query function logs failures with the Lambda request ID. Client responses
can use that request ID to correlate a failed request with CloudWatch logs.

### Alarms

| Alarm | Metric | Default condition |
| --- | --- | --- |
| Query Lambda error rate | `100 * Errors / Invocations` | At least 5% in five minutes |
| Ingestion Lambda error rate | `100 * Errors / Invocations` | At least 5% in five minutes |
| API server errors | API Gateway `5xx` | At least one in five minutes |
| Database throttling | DynamoDB `ThrottledRequests` | At least one in five minutes |

Missing metric data is treated as non-breaching. An `OK` state proves only that
the configured metric threshold is not currently breached; it does not prove
answer quality.

### Recommended production additions

- API and model latency percentiles;
- Bedrock throttling/error metrics;
- ingestion-job failure monitoring;
- synthetic end-to-end questions;
- no-result and unsupported-answer rate;
- citation correctness evaluation;
- alert routing to an owned operational channel;
- dashboards and service-level objectives.

## Cost controls

The deployment creates one monthly AWS Cost Budget, currently configured for
USD 25, and sends an actual-spend alert at 100% through SNS.

Budget notifications are delayed because billing data is not real-time. The
budget is not a hard cap and does not automatically stop the application.

Primary cost drivers are:

- Bedrock generation tokens;
- document embeddings during ingestion;
- S3 Vectors storage and queries;
- Lambda execution and API requests;
- CloudFront requests and data transfer;
- CloudWatch log ingestion and retention.

The architecture avoids always-on EC2, container, database, NAT gateway, and
OpenSearch capacity. This aligns cost with the small and intermittent workload,
but it does not make the service free.

## Operational procedures

### Check deployment outputs

```powershell
terraform -chdir=terraform output
```

### Validate the frontend

Open the `cloudfront_domain_name` output over HTTPS and confirm:

- the page loads without document-level overflow;
- a new session can be created;
- a known question returns an answer and official citation;
- refreshing the page preserves locally known sessions;
- history reloads for the selected session.

### Validate API health

Use a new random session ID:

```powershell
$apiUrl = terraform -chdir=terraform output -raw api_gateway_invoke_url
$sessionId = [guid]::NewGuid().ToString()
$body = @{
  sessionId = $sessionId
  message = "What is Microsoft Copilot Studio?"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "${apiUrl}chat" `
  -ContentType "application/json" `
  -Body $body
```

Then request history:

```powershell
Invoke-RestMethod `
  -Method Get `
  -Uri "${apiUrl}history?sessionId=${sessionId}"
```

### Validate ingestion

After a reviewed Terraform apply changes a source document:

1. inspect the ingestion Lambda logs;
2. find the emitted ingestion job ID;
3. inspect the corresponding Bedrock Knowledge Base job;
4. confirm all expected documents were processed with zero failures;
5. run a retrieval test for text introduced by the change.

### Investigate a failed chat request

1. capture the response `requestId`;
2. open the query Lambda CloudWatch log group;
3. search the relevant time window and request ID;
4. determine whether failure occurred in retrieval, generation, or DynamoDB;
5. inspect the corresponding CloudWatch alarm and AWS service metrics;
6. do not expose full logs or prompts in public issue comments.

### Review cost

- confirm the SNS email subscription remains active;
- check month-to-date Bedrock and S3 Vectors cost;
- review ingestion frequency after document updates;
- investigate unexpected API traffic;
- adjust the budget based on measured usage, not assumptions.

## Recovery considerations

- S3 versioning can recover an earlier knowledge document version.
- The Terraform state bucket is versioned for state-object recovery.
- DynamoDB history has no point-in-time recovery configured in the base plan.
- Application destroy removes managed application resources and data according
  to Terraform/AWS deletion behavior.
- OIDC bootstrap state remains separate and must be managed independently.

