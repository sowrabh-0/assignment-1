output "api_gateway_invoke_url" {
  description = "Invoke URL for the API Gateway HTTP API."
  value       = aws_apigatewayv2_stage.default.invoke_url
}

output "cloudfront_domain_name" {
  description = "CloudFront domain serving the private frontend."
  value       = aws_cloudfront_distribution.frontend.domain_name
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID used for frontend cache invalidation."
  value       = aws_cloudfront_distribution.frontend.id
}

output "knowledge_bucket_name" {
  description = "Private S3 bucket containing the Knowledge Base documents."
  value       = aws_s3_bucket.knowledge.id
}

output "knowledge_base_id_parameter_name" {
  description = "SSM parameter containing the Bedrock Knowledge Base ID."
  value       = aws_ssm_parameter.knowledge_base.name
}

output "generation_model_parameter_name" {
  description = "SSM parameter containing the generation model ARN."
  value       = aws_ssm_parameter.generation_model.name
}
