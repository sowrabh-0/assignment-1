locals {
  monitored_lambdas = {
    query     = aws_lambda_function.query.function_name
    ingestion = aws_lambda_function.ingestion.function_name
  }
}

resource "aws_cloudwatch_metric_alarm" "lambda_error_rate" {
  for_each = local.monitored_lambdas

  alarm_name          = "${local.name_prefix}-${each.key}-lambda-error-rate"
  alarm_description   = "Error percentage for the ${each.key} Lambda"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  threshold           = var.lambda_error_rate_threshold
  treat_missing_data  = "notBreaching"

  metric_query {
    id          = "error_rate"
    expression  = "IF(invocations>0,100*errors/invocations,0)"
    label       = "Lambda error rate"
    return_data = true
  }

  metric_query {
    id          = "errors"
    return_data = false

    metric {
      metric_name = "Errors"
      namespace   = "AWS/Lambda"
      period      = 300
      stat        = "Sum"

      dimensions = {
        FunctionName = each.value
      }
    }
  }

  metric_query {
    id          = "invocations"
    return_data = false

    metric {
      metric_name = "Invocations"
      namespace   = "AWS/Lambda"
      period      = 300
      stat        = "Sum"

      dimensions = {
        FunctionName = each.value
      }
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "api_5xx" {
  alarm_name          = "${local.name_prefix}-api-5xx"
  alarm_description   = "API Gateway HTTP API server errors"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  threshold           = var.api_5xx_threshold
  treat_missing_data  = "notBreaching"

  namespace   = "AWS/ApiGateway"
  metric_name = "5xx"
  period      = 300
  statistic   = "Sum"

  dimensions = {
    ApiId = aws_apigatewayv2_api.chat.id
    Stage = aws_apigatewayv2_stage.default.name
  }
}

resource "aws_cloudwatch_metric_alarm" "dynamodb_throttles" {
  alarm_name          = "${local.name_prefix}-dynamodb-throttles"
  alarm_description   = "Throttled requests on the conversation history table"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  threshold           = var.dynamodb_throttle_threshold
  treat_missing_data  = "notBreaching"

  namespace   = "AWS/DynamoDB"
  metric_name = "ThrottledRequests"
  period      = 300
  statistic   = "Sum"

  dimensions = {
    TableName = aws_dynamodb_table.conversation_history.name
  }
}
