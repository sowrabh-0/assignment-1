# Architecture

## Purpose

The system provides a small documentation assistant whose answers are grounded
in selected official Microsoft Copilot Studio pages. Retrieval-augmented
generation (RAG) is used so the generation model receives relevant source text
at request time instead of relying only on its training data.

## Logical architecture

```mermaid
flowchart TB
    subgraph Public["Public entry points"]
        Browser[User browser]
        CF[CloudFront HTTPS distribution]
        APIGW[API Gateway HTTP API]
    end

    subgraph Application["Application runtime"]
        Frontend[(Private frontend S3 bucket)]
        Query[Query Lambda]
        History[(DynamoDB conversation history)]
    end

    subgraph Knowledge["Knowledge and generation"]
        Source[(Private versioned knowledge S3 bucket)]
        Ingestion[Ingestion Lambda]
        KB[Bedrock Knowledge Base]
        Embedding[Titan Text Embeddings V2]
        Vector[(S3 Vectors index)]
        Generation[Nova Lite inference profile]
    end

    Browser --> CF
    CF -->|SigV4 signed origin request| Frontend
    Browser -->|POST /chat or GET /history| APIGW
    APIGW --> Query
    Query --> History
    Query -->|Retrieve| KB
    Query -->|Converse| Generation

    Source -->|Object create/remove event| Ingestion
    Ingestion -->|StartIngestionJob| KB
    KB -->|Read and chunk| Source
    KB -->|Create embeddings| Embedding
    KB -->|Store/query vectors| Vector
```

## Public and private boundaries

Only two endpoints are intentionally public:

1. the CloudFront HTTPS domain serving the browser application;
2. the API Gateway HTTPS endpoint receiving chat and history requests.

The browser does not receive AWS credentials and cannot directly invoke Lambda,
read DynamoDB, call Bedrock, query S3 Vectors, or access either S3 bucket.

The frontend bucket remains private. Its bucket policy permits `s3:GetObject`
only to the CloudFront service when the request originates from the specific
distribution ARN. CloudFront Origin Access Control signs the request using AWS
Signature Version 4.

The API is currently unauthenticated. CORS restricts browser-based access to the
deployed CloudFront origin, but CORS is not an authorization mechanism. Direct
HTTP clients can still call the API.

## Why the application is not inside a VPC

The runtime depends entirely on managed AWS service APIs:

- API Gateway
- Lambda
- Bedrock
- DynamoDB
- S3
- S3 Vectors
- CloudWatch

There is no private EC2 service, load balancer, RDS database, or other
VPC-resident dependency. Attaching the Lambda functions to subnets would add
network interfaces, security-group management, and either NAT gateways or VPC
endpoints without satisfying a current requirement.

A VPC design should be reconsidered if the functions must reach private
resources, the organization requires private service endpoints, or outbound
traffic must pass through centrally controlled inspection.

## Service responsibilities

### Amazon S3

The knowledge bucket stores curated Markdown files and metadata sidecars. It has
versioning, Block Public Access, and default SSE-S3 encryption.

The frontend bucket stores `index.html`, CSS, JavaScript, and a generated
`config.js`. It has Block Public Access and default SSE-S3 encryption.

### Amazon Bedrock Knowledge Bases

The Knowledge Base manages the connection between the S3 data source, chunking,
the embedding model, S3 Vectors, and retrieval. The configured data-source
prefix is `documents/`.

### Amazon S3 Vectors

The vector index stores floating-point embeddings with 1,024 dimensions and
Euclidean distance. It was selected to avoid operating an always-on OpenSearch
Serverless collection for a small documentation workload.

### AWS Lambda

The query function handles both API routes. It validates input, retrieves source
chunks, calls the generation model, maps citations, stores exchanges, and loads
history.

The ingestion function receives S3 change events and starts a Bedrock ingestion
job. It does not perform document parsing or embedding itself.

### API Gateway HTTP API

The HTTP API provides a managed HTTPS boundary and Lambda proxy integration. It
defines:

- `POST /chat`
- `GET /history`

### DynamoDB

Conversation history uses `session_id` as the partition key and `created_at` as
the sort key. This supports ordered, session-scoped queries without scanning the
table. The `expires_at` attribute enables TTL cleanup.

### SSM Parameter Store

Terraform stores the selected generation model ID and generated Knowledge Base
ID as namespaced SSM `String` parameters. During deployment, those values are
copied into the query Lambda environment. Lambda does not call SSM on every
request.

### CloudWatch, SNS, and AWS Budgets

CloudWatch receives Lambda logs and evaluates the required application alarms.
AWS Budgets publishes the monthly cost notification to an SNS topic with a
confirmed email subscription.

## Main design decisions

| Decision | Reason |
| --- | --- |
| Serverless services | Workload is small, event-driven, and does not require continuously running compute |
| S3 Vectors | Native Bedrock integration with minimal operational infrastructure |
| Retrieve plus Converse | Explicit control over grounding, citations, and IAM resource scope |
| Separate query and ingestion roles | Each function receives only the permissions required by its responsibility |
| Direct S3-to-Lambda ingestion | Small curated source set does not currently justify queue infrastructure |
| Private S3 plus CloudFront OAC | Prevents direct public access to the frontend origin |
| DynamoDB on-demand | Session-key access pattern and low/unpredictable request volume |
| Separate bootstrap state | Application destroy cannot remove the role executing the application pipeline |

## Terraform outputs

The deployment exposes operational values through
[`terraform/outputs.tf`](../terraform/outputs.tf):

- API Gateway invoke URL
- CloudFront domain name
- CloudFront distribution ID
- knowledge bucket name
- Knowledge Base ID parameter name
- generation model parameter name

Consumers should obtain generated identifiers from Terraform outputs or SSM
rather than hardcoding deployed IDs into source code.

