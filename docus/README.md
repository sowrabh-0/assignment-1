# Project Documentation

This documentation explains how the Amazon Bedrock RAG chatbot is designed,
implemented, deployed, and operated. It is intended for reviewers, maintainers,
and engineers who are new to this repository.

The chatbot answers questions from a curated collection of official Microsoft
Copilot Studio documentation. It retrieves relevant source passages before
asking a foundation model to generate an answer, returns citations to the
original Microsoft Learn pages, and stores session-scoped conversation history.

## Documentation map

| Document | Purpose |
| --- | --- |
| [Architecture](architecture.md) | Components, boundaries, and design decisions |
| [Runtime flows](runtime-flows.md) | Document ingestion, chat requests, citations, and history |
| [Implementation guide](implementation.md) | How the repository and Terraform implement each component |
| [CI/CD and GitHub OIDC](cicd-and-oidc.md) | Authentication, planning, review, apply, and destroy |
| [Security and operations](security-and-operations.md) | IAM, data protection, monitoring, cost, and limitations |
| [Reviewer guide](reviewer-guide.md) | Suggested review order and verification checklist |

## System summary

```mermaid
flowchart LR
    Docs[Curated Copilot Studio documents]
    KnowledgeS3[(Private knowledge S3)]
    Ingest[Ingestion Lambda]
    KB[Bedrock Knowledge Base]
    Vectors[(S3 Vectors)]

    Browser[Browser]
    CloudFront[CloudFront]
    FrontendS3[(Private frontend S3)]
    API[API Gateway HTTP API]
    Query[Query Lambda]
    Model[Amazon Nova Lite]
    History[(DynamoDB history)]

    Docs --> KnowledgeS3
    KnowledgeS3 --> Ingest --> KB
    KB --> Vectors

    Browser --> CloudFront --> FrontendS3
    Browser --> API --> Query
    Query --> KB
    Query --> Model
    Query --> History
```

## Key characteristics

- AWS infrastructure is managed with Terraform.
- The deployment Region is configurable and currently targets Mumbai
  (`ap-south-1`).
- The frontend and knowledge S3 buckets are private.
- CloudFront serves the static frontend through Origin Access Control.
- API Gateway exposes `POST /chat` and `GET /history`.
- The query Lambda uses Bedrock `Retrieve` followed by `Converse`.
- Amazon Titan Text Embeddings V2 produces 1,024-dimensional embeddings.
- Amazon S3 Vectors stores the document vectors.
- DynamoDB stores session exchanges and expires them using TTL.
- S3 document changes automatically request a Knowledge Base ingestion job.
- GitHub Actions obtains temporary AWS credentials through OIDC.
- Pull requests create reviewable plans but never apply infrastructure.
- Manual apply uses the exact saved Terraform plan selected by the reviewer.

## Repository entry points

| Area | Location |
| --- | --- |
| Frontend | [`app/frontend/`](../app/frontend/) |
| Query Lambda | [`app/lambdas/query/handler.py`](../app/lambdas/query/handler.py) |
| Ingestion Lambda | [`app/lambdas/ingestion/handler.py`](../app/lambdas/ingestion/handler.py) |
| Knowledge documents | [`documents/`](../documents/) |
| Application Terraform | [`terraform/`](../terraform/) |
| OIDC bootstrap Terraform | [`bootstrap/`](../bootstrap/) |
| GitHub Actions workflow | [`.github/workflows/infrastructure.yml`](../.github/workflows/infrastructure.yml) |
| Automated tests | [`tests/`](../tests/) |

## Scope boundaries

The current implementation is intentionally minimal. It does not include user
authentication, WAF, automated crawling of Microsoft Learn, an ingestion queue
or dead-letter queue, or customer-managed KMS keys. These are documented as
known limitations rather than implied capabilities.

