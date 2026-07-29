data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_cloudwatch_log_group" "query" {
  name              = "/aws/lambda/${local.name_prefix}-query"
  retention_in_days = 14
}

resource "aws_cloudwatch_log_group" "ingestion" {
  name              = "/aws/lambda/${local.name_prefix}-ingestion"
  retention_in_days = 14
}

resource "aws_iam_role" "query_lambda" {
  name               = "${local.name_prefix}-query-lambda"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

locals {
  generation_inference_profile_arn = "arn:${data.aws_partition.current.partition}:bedrock:${var.aws_region}:${data.aws_caller_identity.current.account_id}:inference-profile/${var.generation_model_id}"
  generation_foundation_model_arns = [
    for region in [
      "ap-northeast-1",
      "ap-northeast-2",
      "ap-northeast-3",
      "ap-south-1",
      "ap-southeast-1",
      "ap-southeast-2"
    ] : "arn:${data.aws_partition.current.partition}:bedrock:${region}::foundation-model/amazon.nova-lite-v1:0"
  ]
}

data "aws_iam_policy_document" "query_lambda" {
  statement {
    sid       = "RetrieveKnowledge"
    effect    = "Allow"
    actions   = ["bedrock:Retrieve"]
    resources = [aws_bedrockagent_knowledge_base.this.arn]
  }

  statement {
    sid     = "InvokeGenerationModel"
    effect  = "Allow"
    actions = ["bedrock:InvokeModel"]
    resources = concat(
      [local.generation_inference_profile_arn],
      local.generation_foundation_model_arns
    )
  }

  statement {
    sid    = "ReadWriteConversationHistory"
    effect = "Allow"
    actions = [
      "dynamodb:PutItem",
      "dynamodb:Query"
    ]
    resources = [aws_dynamodb_table.conversation_history.arn]
  }

  statement {
    sid    = "WriteFunctionLogs"
    effect = "Allow"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents"
    ]
    resources = ["${aws_cloudwatch_log_group.query.arn}:*"]
  }
}

resource "aws_iam_role_policy" "query_lambda" {
  name   = "${local.name_prefix}-query-lambda"
  role   = aws_iam_role.query_lambda.id
  policy = data.aws_iam_policy_document.query_lambda.json
}

resource "aws_iam_role" "ingestion_lambda" {
  name               = "${local.name_prefix}-ingestion-lambda"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

data "aws_iam_policy_document" "ingestion_lambda" {
  statement {
    sid       = "StartKnowledgeBaseIngestion"
    effect    = "Allow"
    actions   = ["bedrock:StartIngestionJob"]
    resources = [aws_bedrockagent_knowledge_base.this.arn]
  }

  statement {
    sid    = "WriteFunctionLogs"
    effect = "Allow"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents"
    ]
    resources = ["${aws_cloudwatch_log_group.ingestion.arn}:*"]
  }
}

resource "aws_iam_role_policy" "ingestion_lambda" {
  name   = "${local.name_prefix}-ingestion-lambda"
  role   = aws_iam_role.ingestion_lambda.id
  policy = data.aws_iam_policy_document.ingestion_lambda.json
}

resource "aws_lambda_function" "query" {
  function_name = "${local.name_prefix}-query"
  description   = "Retrieves Copilot Studio sources and generates grounded answers"
  role          = aws_iam_role.query_lambda.arn
  runtime       = "python3.13"
  handler       = "handler.lambda_handler"
  filename      = "${path.module}/build/query-lambda.zip"

  source_code_hash = filebase64sha256("${path.module}/build/query-lambda.zip")
  memory_size      = 256
  timeout          = 29

  environment {
    variables = {
      HISTORY_TABLE_NAME = aws_dynamodb_table.conversation_history.name
      HISTORY_TTL_DAYS   = tostring(var.history_ttl_days)
      KNOWLEDGE_BASE_ID  = aws_ssm_parameter.knowledge_base.value
      MODEL_ID           = aws_ssm_parameter.generation_model.value
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.query,
    aws_iam_role_policy.query_lambda
  ]
}

resource "aws_lambda_function" "ingestion" {
  function_name = "${local.name_prefix}-ingestion"
  description   = "Starts Bedrock Knowledge Base ingestion after S3 changes"
  role          = aws_iam_role.ingestion_lambda.arn
  runtime       = "python3.13"
  handler       = "handler.lambda_handler"
  filename      = "${path.module}/build/ingestion-lambda.zip"

  source_code_hash = filebase64sha256("${path.module}/build/ingestion-lambda.zip")
  memory_size      = 128
  timeout          = 30

  environment {
    variables = {
      DATA_SOURCE_ID    = aws_bedrockagent_data_source.documents.data_source_id
      KNOWLEDGE_BASE_ID = aws_bedrockagent_knowledge_base.this.id
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.ingestion,
    aws_iam_role_policy.ingestion_lambda
  ]
}

resource "aws_lambda_permission" "allow_knowledge_bucket" {
  statement_id   = "AllowKnowledgeBucketInvocation"
  action         = "lambda:InvokeFunction"
  function_name  = aws_lambda_function.ingestion.function_name
  principal      = "s3.amazonaws.com"
  source_arn     = aws_s3_bucket.knowledge.arn
  source_account = data.aws_caller_identity.current.account_id
}

resource "aws_s3_bucket_notification" "knowledge" {
  bucket = aws_s3_bucket.knowledge.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.ingestion.arn
    events = [
      "s3:ObjectCreated:*",
      "s3:ObjectRemoved:*"
    ]
    filter_prefix = "documents/"
  }

  depends_on = [aws_lambda_permission.allow_knowledge_bucket]
}
