locals {
  document_files = fileset("${path.module}/../documents", "**")
  document_content_types = {
    ".html" = "text/html; charset=utf-8"
    ".json" = "application/json"
    ".md"   = "text/markdown; charset=utf-8"
    ".pdf"  = "application/pdf"
    ".txt"  = "text/plain; charset=utf-8"
  }
}

resource "aws_s3_object" "knowledge_documents" {
  for_each = local.document_files

  bucket       = aws_s3_bucket.knowledge.id
  key          = "documents/${each.value}"
  source       = "${path.module}/../documents/${each.value}"
  etag         = filemd5("${path.module}/../documents/${each.value}")
  content_type = lookup(local.document_content_types, lower(regex("\\.[^.]+$", each.value)), "application/octet-stream")

  depends_on = [aws_s3_bucket_notification.knowledge]
}
