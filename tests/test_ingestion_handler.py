import importlib
import os

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_EC2_METADATA_DISABLED", "true")
os.environ.setdefault("DATA_SOURCE_ID", "DATASOURCE1")
os.environ.setdefault("KNOWLEDGE_BASE_ID", "TESTKB1234")

handler = importlib.import_module("app.lambdas.ingestion.handler")


class FakeBedrockAgent:
    def __init__(self):
        self.calls = []

    def start_ingestion_job(self, **kwargs):
        self.calls.append(kwargs)
        return {"ingestionJob": {"ingestionJobId": "JOB123"}}


def test_s3_change_starts_ingestion(monkeypatch):
    bedrock = FakeBedrockAgent()
    monkeypatch.setattr(handler, "BEDROCK_AGENT", bedrock)

    result = handler.lambda_handler(
        {
            "Records": [
                {
                    "s3": {
                        "object": {
                            "key": "documents/copilot-studio-overview.md"
                        }
                    }
                }
            ]
        },
        None,
    )

    assert result == {"started": True, "ingestionJobId": "JOB123"}
    assert bedrock.calls == [
        {
            "knowledgeBaseId": "TESTKB1234",
            "dataSourceId": "DATASOURCE1",
            "description": "Automatic sync for 1 S3 change(s)",
        }
    ]


def test_event_without_documents_does_not_start_ingestion(monkeypatch):
    bedrock = FakeBedrockAgent()
    monkeypatch.setattr(handler, "BEDROCK_AGENT", bedrock)

    result = handler.lambda_handler({"Records": []}, None)

    assert result == {"started": False}
    assert bedrock.calls == []
