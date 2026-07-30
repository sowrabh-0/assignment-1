import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_every_knowledge_document_has_official_metadata():
    documents = sorted(ROOT.joinpath("documents").glob("*.md"))
    assert documents, "At least one knowledge document is required"

    for document in documents:
        metadata_path = document.with_name(f"{document.name}.metadata.json")
        assert metadata_path.is_file(), f"Missing sidecar for {document.name}"

        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        attributes = metadata["metadataAttributes"]
        source_url = attributes["source_url"]["value"]["stringValue"]
        assert source_url.startswith(
            "https://learn.microsoft.com/en-us/microsoft-copilot-studio/"
        )
        assert attributes["title"]["value"]["stringValue"].strip()
        assert (
            attributes["product"]["value"]["stringValue"]
            == "Microsoft Copilot Studio"
        )


def test_lambda_iam_has_no_global_wildcard_permissions():
    terraform = ROOT.joinpath("terraform", "lambdas.tf").read_text(
        encoding="utf-8"
    )

    assert 'resources = ["*"]' not in terraform
    assert not re.search(r'"[a-z0-9-]+:\*"', terraform)
    assert 'actions   = ["bedrock:Retrieve"]' in terraform
    assert re.search(r'actions\s*=\s*\["bedrock:InvokeModel"\]', terraform)
    assert 'actions   = ["bedrock:StartIngestionJob"]' in terraform


def test_required_outputs_are_declared():
    outputs = ROOT.joinpath("terraform", "outputs.tf").read_text(encoding="utf-8")
    assert 'output "api_gateway_invoke_url"' in outputs
    assert 'output "cloudfront_domain_name"' in outputs
    assert 'output "cloudfront_distribution_id"' in outputs


def test_s3_vectors_preserves_bedrock_generated_metadata():
    terraform = ROOT.joinpath("terraform", "knowledge_base.tf").read_text(
        encoding="utf-8"
    )

    assert '"AMAZON_BEDROCK_TEXT"' in terraform
    assert '"AMAZON_BEDROCK_METADATA"' in terraform
    assert "replace_triggered_by = [aws_bedrockagent_knowledge_base.this]" in terraform


def test_session_history_is_scoped_and_available_to_frontend():
    api = ROOT.joinpath("terraform", "api.tf").read_text(encoding="utf-8")
    lambdas = ROOT.joinpath("terraform", "lambdas.tf").read_text(
        encoding="utf-8"
    )
    frontend = ROOT.joinpath("app", "frontend", "app.js").read_text(
        encoding="utf-8"
    )

    assert 'route_key = "GET /history"' in api
    assert '"dynamodb:Query"' in lambdas
    assert "/history?sessionId=" in frontend
    assert "sessionListKey" in frontend
    assert "crypto.randomUUID()" in frontend


def test_frontend_content_is_normalized_across_platforms():
    terraform = ROOT.joinpath("terraform", "frontend.tf").read_text(
        encoding="utf-8"
    )

    assert 'content      = replace(file(' in terraform
    assert 'etag         = md5(replace(file(' in terraform
    assert '"\\r\\n"' in terraform
