Chatbot on Amazon Bedrock + RAG — Task Brief
 
Infrastructure — what needs to be achieved
 
Store source documents for the knowledge base in a private S3 bucket, versioned, encrypted at rest.

Stand up a Bedrock Knowledge Base backed by that S3 bucket, with a vector store of your choice (might incur some cost)

Build a query-handling Lambda that calls Bedrock's RetrieveAndGenerate (or Retrieve + InvokeModel separately) and returns an answer with citations.

Build an ingestion path so that new/updated documents in S3 trigger a knowledge base sync automatically, without manual intervention.

Expose the chatbot through an API Gateway HTTP API, with the model ID and Knowledge Base ID read from SSM Parameter Store at deploy time — not hardcoded.

Store per-session conversation history in DynamoDB, keyed by session ID, with a TTL so old sessions expire automatically.

Serve a minimal chat frontend from a private S3 bucket via CloudFront .

Scope every Lambda's IAM role to only the Bedrock/S3/DynamoDB actions it actually needs — no wildcard permissions.

Add CloudWatch alarms for: Lambda error rate, API Gateway 5xx rate, and DynamoDB throttled requests.

Set up an AWS Budget with an SNS alert at a defined monthly spend threshold — this is not optional given Bedrock's pricing model.

Output the API Gateway invoke URL and the CloudFront domain name.
 
Pipeline — what needs to be achieved
 
Store Terraform state remotely in the shared S3 bucket with state locking.

Set up OIDC from GitHub Actions to AWS using an existing IAM role — no stored keys.

Create a workflow that can run plan, apply, and destroy.

Trigger it manually (user selects the action) and automatically (plan only) on pull requests.

Post the plan output somewhere reviewable on the PR — not just buried in workflow logs.

Apply the exact plan artifact that was reviewed 
 
 
The source documents which you use could be of your choice of the chatbot you are about to build. For eg, you could use Terraform/Kubernetes official documentation and build a minimal chatbot.
 
