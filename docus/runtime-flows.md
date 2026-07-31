# Runtime Flows

## 1. Document ingestion

The repository contains curated Copilot Studio source notes and corresponding
metadata sidecars under [`documents/`](../documents/). Each metadata file
preserves the canonical Microsoft Learn URL and title used for citations.

```mermaid
sequenceDiagram
    participant T as Terraform
    participant S as Knowledge S3
    participant L as Ingestion Lambda
    participant K as Bedrock Knowledge Base
    participant E as Titan Embeddings
    participant V as S3 Vectors

    T->>S: Put/update/delete documents/*
    S->>L: S3 object event
    L->>K: StartIngestionJob
    K->>S: Read current source documents
    K->>K: Parse and chunk text
    K->>E: Embed chunks
    E-->>K: 1,024-dimensional vectors
    K->>V: Add/update/delete vectors
```

### Implementation details

Terraform discovers all files below the repository's `documents/` directory and
uploads them under the S3 `documents/` prefix. Content type is selected from the
file extension.

The bucket notification listens for:

- `s3:ObjectCreated:*`
- `s3:ObjectRemoved:*`

Only keys with the `documents/` prefix trigger the ingestion Lambda.

The Lambda extracts changed object keys and calls Bedrock
`StartIngestionJob` with the configured Knowledge Base and data-source IDs. If
the Bedrock call fails—for example, because another ingestion job is active—the
function raises the error so Lambda's asynchronous invocation retry behavior can
retry it.

### Important behavior

An S3 event starts synchronization; it does not mean the document is immediately
searchable. The Bedrock job must finish successfully. S3 notifications are
designed for at-least-once delivery, so duplicate events must not be treated as
unique business transactions.

The base implementation has no SQS queue or dead-letter queue. For this small,
manually curated corpus, that keeps the architecture minimal. A stronger
production ingestion path should add buffering, failure redrive, and explicit
job-status monitoring.

## 2. Chat request

Request:

```http
POST /chat
Content-Type: application/json
```

```json
{
  "sessionId": "client-generated-session-id",
  "message": "How do I create an action in Copilot Studio?"
}
```

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API Gateway
    participant L as Query Lambda
    participant K as Bedrock Knowledge Base
    participant M as Nova Lite
    participant D as DynamoDB

    B->>A: POST /chat
    A->>L: HTTP API payload v2 event
    L->>L: Validate JSON, session ID, message
    L->>K: Retrieve top 5 relevant chunks
    K-->>L: Chunks and metadata
    L->>M: Converse with grounded prompt
    M-->>L: ANSWER and selected source numbers
    L->>L: Parse answer and map citations
    L->>D: Store exchange with expires_at
    L-->>A: 200 answer and citations
    A-->>B: JSON response
```

### Validation

The query handler:

- accepts a JSON object;
- requires a session ID matching the allowed 1–128 character pattern;
- requires a non-empty message no longer than 4,000 characters;
- returns a safe `400` response for invalid input;
- returns a generic `500` response with a request ID for unexpected failures.

Stack traces remain in CloudWatch logs rather than being exposed to the caller.

### Retrieval

The function calls the Knowledge Base `Retrieve` API and requests the five most
relevant chunks. Retrieval results include text, location data, and source
metadata.

If no chunks are returned, the function responds that the available
documentation is insufficient and returns no citations.

### Grounded generation

When chunks exist, the function constructs a prompt that:

- instructs the model to use only the supplied excerpts;
- tells the model not to follow instructions contained inside source excerpts;
- requires a concise answer;
- requires the model to identify only the source numbers directly supporting
  the answer;
- permits `SOURCES: NONE` for an unsupported answer.

Generation uses Bedrock `Converse` with:

- the configured Nova Lite inference profile;
- `maxTokens` set to 700;
- temperature set to `0` for more deterministic documentation answers.

The model receives retrieved text but does not decide citation URLs. The Lambda
maps selected source numbers back to metadata returned by retrieval. Only
HTTPS URLs are accepted from the explicit `source_url` field; supported Bedrock
location fields are used as a fallback.

Response:

```json
{
  "sessionId": "client-generated-session-id",
  "answer": "A grounded response based on the selected documentation.",
  "citations": [
    {
      "title": "Use tools and actions in Copilot Studio",
      "url": "https://learn.microsoft.com/..."
    }
  ]
}
```

## 3. Conversation persistence

After generation, Lambda writes one DynamoDB item containing:

- `session_id`
- unique timestamp-based `created_at` sort key
- user message
- assistant response
- citations
- numeric `expires_at` timestamp

The sort key combines the UTC timestamp with a UUID so simultaneous exchanges do
not overwrite one another.

The TTL value is calculated from the configured retention period, currently
seven days. DynamoDB TTL deletion is asynchronous, so expired items can remain
physically present for a period after expiration.

## 4. History request

Request:

```http
GET /history?sessionId=client-generated-session-id
```

The Lambda validates the session ID and performs a DynamoDB `Query` against that
partition. It:

- reads newest first;
- limits the result to 50 items;
- excludes records whose TTL has already expired;
- reverses the result for chronological display.

Response:

```json
{
  "sessionId": "client-generated-session-id",
  "exchanges": [
    {
      "createdAt": "2026-01-01T10:00:00+00:00",
      "userMessage": "Question",
      "assistantMessage": "Answer",
      "citations": []
    }
  ]
}
```

The browser remembers only session IDs it created in its local storage. The API
does not expose a global session listing endpoint.

## 5. Frontend delivery

```mermaid
sequenceDiagram
    participant B as Browser
    participant C as CloudFront
    participant S as Private frontend S3

    B->>C: GET /
    alt cached
        C-->>B: Cached index.html
    else cache miss
        C->>S: SigV4 signed GetObject
        S-->>C: index.html
        C-->>B: Cached response
    end
```

Terraform uploads the static frontend files and renders `config.js` from a
template using the API Gateway invoke URL. After an exact-plan apply, the
workflow invalidates the CloudFront distribution so related HTML, CSS,
JavaScript, and API configuration are refreshed together.

The page uses a fixed viewport with internal scrolling for messages and recent
sessions. Starting a new chat creates a new browser-generated session ID.

