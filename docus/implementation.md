# Implementation Guide

## Repository structure

```text
.
|-- .github/workflows/infrastructure.yml
|-- app/
|   |-- frontend/
|   `-- lambdas/
|       |-- ingestion/handler.py
|       `-- query/handler.py
|-- bootstrap/
|-- documents/
|-- docus/
|-- scripts/
|-- terraform/
`-- tests/
```

## Terraform foundation

[`terraform/main.tf`](../terraform/main.tf) configures the AWS provider,
discovers the active AWS account and partition, and applies common project,
environment, and ownership tags.

Names are derived from:

```text
<project>-<environment>-<purpose>-<account-id>
```

Including the account ID avoids globally unique S3 bucket-name collisions.

Provider and Terraform version constraints are declared in
[`terraform/versions.tf`](../terraform/versions.tf). Remote backend values are
supplied during `terraform init`, not hardcoded into the committed
configuration.

## Storage resources

[`terraform/storage.tf`](../terraform/storage.tf) creates:

### Knowledge bucket

- private S3 bucket;
- all four S3 Block Public Access controls;
- versioning;
- SSE-S3 default encryption.

### Frontend bucket

- separate private S3 bucket;
- all four S3 Block Public Access controls;
- SSE-S3 default encryption.

Separate buckets make their access policies and lifecycles independent.
Bedrock receives access only to the knowledge source prefix, while CloudFront
receives read access only to frontend objects.

### Conversation table

The DynamoDB table uses on-demand billing and:

```text
partition key: session_id
sort key:      created_at
TTL field:     expires_at
```

Server-side encryption is enabled.

## Knowledge Base and vector index

[`terraform/knowledge_base.tf`](../terraform/knowledge_base.tf) creates:

1. an S3 Vectors vector bucket;
2. a floating-point vector index;
3. the Bedrock Knowledge Base service role;
4. the Bedrock Knowledge Base;
5. the S3 data source;
6. SSM parameters for the model and Knowledge Base IDs.

The vector index dimension is tied to the embedding model configuration. Both
must remain compatible. The Bedrock-generated text and metadata fields are
declared non-filterable as required by this integration.

The Knowledge Base service role can:

- invoke only the configured embedding model;
- list only the knowledge bucket's `documents/` prefix;
- read objects only below that prefix;
- use only the configured vector index actions and ARN.

The data source uses a deletion policy that removes vectors when source
documents disappear. Terraform replaces the data source when the Knowledge Base
is replaced, preventing an old data-source ID from being retained against a new
Knowledge Base.

## Document publishing

[`terraform/documents.tf`](../terraform/documents.tf) discovers the repository's
curated document set and creates one `aws_s3_object` per file. File hashes drive
updates. Each source Markdown file has a `.metadata.json` sidecar containing its
canonical URL and title.

The S3 notification is created before document objects are uploaded. This
dependency ensures initial uploads can trigger ingestion rather than occurring
before the trigger exists.

## Lambda packaging

[`scripts/package_lambdas.py`](../scripts/package_lambdas.py) creates:

- `terraform/build/query-lambda.zip`
- `terraform/build/ingestion-lambda.zip`

The build is deterministic:

- source line endings are normalized to LF;
- ZIP timestamps are fixed;
- permissions and archive metadata are fixed;
- each archive contains `handler.py`.

This prevents Windows and Linux runners from generating different hashes for
equivalent Lambda source.

## Lambda functions and IAM

[`terraform/lambdas.tf`](../terraform/lambdas.tf) creates two Python 3.13
functions, their log groups, execution roles, inline policies, permissions, and
the S3 trigger.

### Query function configuration

| Setting | Value source |
| --- | --- |
| `HISTORY_TABLE_NAME` | DynamoDB table resource |
| `HISTORY_TTL_DAYS` | Terraform variable |
| `KNOWLEDGE_BASE_ID` | SSM parameter value created by Terraform |
| `MODEL_ID` | SSM parameter value created by Terraform |

The identifiers are stored in Lambda environment variables at deployment. They
are not secrets and the function does not retrieve them from SSM per request.

The query role allows only:

- `bedrock:Retrieve` against the Knowledge Base ARN;
- `bedrock:InvokeModel` against the selected inference profile and its permitted
  destination foundation-model ARNs;
- `dynamodb:PutItem` and `dynamodb:Query` on the history table;
- log-stream creation and writes to its own log group.

### Ingestion function configuration

| Setting | Value source |
| --- | --- |
| `DATA_SOURCE_ID` | Bedrock data-source resource |
| `KNOWLEDGE_BASE_ID` | Bedrock Knowledge Base resource |

The ingestion role allows only `bedrock:StartIngestionJob` on the Knowledge Base
and writes to its own log group.

### Invocation resource policies

Identity policies allow a function to call other services. Separate Lambda
resource policies allow:

- the knowledge S3 bucket to invoke the ingestion function;
- the API Gateway execution ARN to invoke the query function for each defined
  route.

## API Gateway

[`terraform/api.tf`](../terraform/api.tf) creates an API Gateway v2 HTTP API,
one Lambda proxy integration, two routes, and an auto-deploying `$default`
stage.

CORS allows:

- `GET` and `POST`;
- the `content-type` header;
- the deployed CloudFront HTTPS origin.

The integration uses HTTP API payload format version 2.0 and a timeout aligned
with the query Lambda timeout.

## Frontend and CloudFront

[`terraform/frontend.tf`](../terraform/frontend.tf) creates:

- CloudFront Origin Access Control using SigV4;
- an optimized managed cache policy;
- the CloudFront distribution;
- a private S3 bucket policy restricted to that distribution;
- one S3 object per static frontend asset;
- a generated `config.js` containing the API invoke URL.

Frontend text content and ETags are normalized to LF so Terraform plans remain
stable across developer Windows machines and Linux CI runners.

The CloudFront default certificate provides HTTPS for the generated CloudFront
domain. A custom domain and ACM certificate are outside the current scope.

## Monitoring and budget

[`terraform/monitoring.tf`](../terraform/monitoring.tf) creates four alarms:

- query Lambda error percentage;
- ingestion Lambda error percentage;
- API Gateway 5xx responses;
- DynamoDB throttled requests.

Each alarm evaluates one five-minute period and treats missing data as
non-breaching.

[`terraform/budget.tf`](../terraform/budget.tf) creates:

- one SNS topic;
- a resource policy allowing AWS Budgets to publish from the same account;
- one email subscription;
- one monthly cost budget;
- an actual-spend alert at 100% of the configured limit.

The email subscription must be confirmed by its recipient before notifications
can be delivered.

## Variables and outputs

[`terraform/variables.tf`](../terraform/variables.tf) validates deployment
inputs such as names, model identifiers, embedding dimension, TTL, budget, and
alarm thresholds.

[`terraform/dev.tfvars.example`](../terraform/dev.tfvars.example) documents
development defaults without containing the real alert address.

[`terraform/outputs.tf`](../terraform/outputs.tf) publishes the endpoints and
resource identifiers needed for operation and post-deployment cache
invalidation.

## Tests

The [`tests/`](../tests/) directory covers:

- input validation;
- retrieval and generation behavior;
- citation mapping;
- unsupported-answer behavior;
- history storage and retrieval;
- ingestion events;
- deterministic packaging;
- document metadata contracts;
- IAM wildcard restrictions;
- required Terraform outputs;
- workflow plan/apply/destroy contracts.

Repository-contract tests complement Terraform validation by checking
assignment-specific rules that Terraform's type system cannot express.

