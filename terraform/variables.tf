variable "aws_region" {
  description = "AWS Region where all application resources are deployed."
  type        = string

  validation {
    condition     = length(trimspace(var.aws_region)) > 0
    error_message = "aws_region must be provided."
  }
}

variable "project_name" {
  description = "Short project name used in resource names."
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,20}$", var.project_name))
    error_message = "project_name must be 2-21 lowercase letters, numbers, or hyphens and start with a letter."
  }
}

variable "environment" {
  description = "Deployment environment name."
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,12}$", var.environment))
    error_message = "environment must be 2-13 lowercase letters, numbers, or hyphens and start with a letter."
  }
}

variable "generation_model_id" {
  description = "Bedrock model or system-defined inference profile ID used by the Converse API."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9._:-]+$", var.generation_model_id))
    error_message = "generation_model_id must be a valid Bedrock model or inference profile ID."
  }
}

variable "embedding_model_arn" {
  description = "Bedrock embedding model ARN used by the Knowledge Base."
  type        = string

  validation {
    condition     = can(regex("^arn:[^:]+:bedrock:", var.embedding_model_arn))
    error_message = "embedding_model_arn must be a Bedrock ARN."
  }
}

variable "embedding_dimension" {
  description = "Vector dimension produced by the selected embedding model."
  type        = number

  validation {
    condition     = var.embedding_dimension >= 1 && var.embedding_dimension <= 4096
    error_message = "embedding_dimension must match the selected model and be between 1 and 4096."
  }
}

variable "history_ttl_days" {
  description = "Number of days before DynamoDB conversation records expire."
  type        = number

  validation {
    condition     = var.history_ttl_days >= 1
    error_message = "history_ttl_days must be at least 1."
  }
}

variable "budget_limit_usd" {
  description = "Monthly AWS cost budget in USD."
  type        = number

  validation {
    condition     = var.budget_limit_usd > 0
    error_message = "budget_limit_usd must be greater than zero."
  }
}

variable "budget_alert_email" {
  description = "Email address subscribed to the AWS Budget SNS topic."
  type        = string

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.budget_alert_email))
    error_message = "budget_alert_email must be a valid email address."
  }
}

variable "lambda_error_rate_threshold" {
  description = "Percentage error-rate threshold for Lambda alarms."
  type        = number

  validation {
    condition     = var.lambda_error_rate_threshold > 0 && var.lambda_error_rate_threshold <= 100
    error_message = "lambda_error_rate_threshold must be greater than 0 and at most 100."
  }
}

variable "api_5xx_threshold" {
  description = "Number of API Gateway 5xx responses in one period that triggers the alarm."
  type        = number

  validation {
    condition     = var.api_5xx_threshold >= 1
    error_message = "api_5xx_threshold must be at least 1."
  }
}

variable "dynamodb_throttle_threshold" {
  description = "Number of DynamoDB throttled requests in one period that triggers the alarm."
  type        = number

  validation {
    condition     = var.dynamodb_throttle_threshold >= 1
    error_message = "dynamodb_throttle_threshold must be at least 1."
  }
}
