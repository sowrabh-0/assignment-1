import importlib
import json
import os

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_EC2_METADATA_DISABLED", "true")
os.environ.setdefault("HISTORY_TABLE_NAME", "test-history")
os.environ.setdefault("HISTORY_TTL_DAYS", "7")
os.environ.setdefault("KNOWLEDGE_BASE_ID", "TESTKB1234")
os.environ.setdefault("MODEL_ID", "apac.amazon.test-v1:0")

handler = importlib.import_module("app.lambdas.query.handler")


class FakeContext:
    aws_request_id = "request-123"


class FakeKnowledgeBaseRuntime:
    def __init__(self):
        self.calls = []

    def retrieve(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "retrievalResults": [
                {
                    "content": {
                        "text": "Knowledge sources ground an agent's answers."
                    },
                    "metadata": {
                        "source_url": "https://learn.microsoft.com/example",
                        "title": "Official article",
                    },
                    "location": {
                        "s3Location": {
                            "uri": "s3://private-bucket/document.md"
                        }
                    },
                }
            ]
        }


class FakeModelRuntime:
    def __init__(self):
        self.calls = []

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "output": {
                "message": {
                    "content": [
                        {
                            "text": (
                                "ANSWER: Use a configured knowledge source.\n"
                                "SOURCES: 1"
                            )
                        }
                    ]
                }
            }
        }


class FakeTable:
    def __init__(self):
        self.items = []

    def put_item(self, **kwargs):
        self.items.append(kwargs["Item"])

    def query(self, **kwargs):
        session_id = kwargs["ExpressionAttributeValues"][":session_id"]
        items = [
            item for item in self.items if item["session_id"] == session_id
        ]
        items.sort(key=lambda item: item["created_at"], reverse=True)
        return {"Items": items[: kwargs["Limit"]]}


def test_valid_request_returns_answer_and_stores_history(monkeypatch):
    knowledge_base = FakeKnowledgeBaseRuntime()
    model = FakeModelRuntime()
    table = FakeTable()
    monkeypatch.setattr(handler, "BEDROCK_KB", knowledge_base)
    monkeypatch.setattr(handler, "BEDROCK_RUNTIME", model)
    monkeypatch.setattr(handler, "HISTORY_TABLE", table)

    result = handler.lambda_handler(
        {
            "body": json.dumps(
                {
                    "sessionId": "session-123",
                    "message": "How do knowledge sources work?",
                }
            )
        },
        FakeContext(),
    )

    assert result["statusCode"] == 200
    body = json.loads(result["body"])
    assert body["answer"] == "Use a configured knowledge source."
    assert body["citations"] == [
        {
            "title": "Official article",
            "url": "https://learn.microsoft.com/example",
        }
    ]
    assert knowledge_base.calls[0]["knowledgeBaseId"] == "TESTKB1234"
    assert model.calls[0]["modelId"] == "apac.amazon.test-v1:0"
    prompt = model.calls[0]["messages"][0]["content"][0]["text"]
    assert "Knowledge sources ground an agent's answers." in prompt
    assert table.items[0]["session_id"] == "session-123"
    assert table.items[0]["expires_at"] > 0


def test_history_returns_session_exchanges_in_chronological_order(monkeypatch):
    table = FakeTable()
    table.items = [
        {
            "session_id": "session-123",
            "created_at": "2026-07-29T10:01:00+00:00#second",
            "user_message": "Second question",
            "assistant_message": "Second answer",
            "citations": [],
            "expires_at": 4102444800,
        },
        {
            "session_id": "session-123",
            "created_at": "2026-07-29T10:00:00+00:00#first",
            "user_message": "First question",
            "assistant_message": "First answer",
            "citations": [{"title": "Source", "url": "https://example.com"}],
            "expires_at": 4102444800,
        },
        {
            "session_id": "another-session",
            "created_at": "2026-07-29T09:00:00+00:00#other",
            "user_message": "Other question",
            "assistant_message": "Other answer",
            "citations": [],
            "expires_at": 4102444800,
        },
    ]
    monkeypatch.setattr(handler, "HISTORY_TABLE", table)

    result = handler.lambda_handler(
        {
            "requestContext": {"http": {"method": "GET"}},
            "queryStringParameters": {"sessionId": "session-123"},
        },
        FakeContext(),
    )

    assert result["statusCode"] == 200
    body = json.loads(result["body"])
    assert [item["userMessage"] for item in body["exchanges"]] == [
        "First question",
        "Second question",
    ]
    assert body["exchanges"][0]["createdAt"] == "2026-07-29T10:00:00+00:00"


def test_history_rejects_invalid_session(monkeypatch):
    table = FakeTable()
    monkeypatch.setattr(handler, "HISTORY_TABLE", table)

    result = handler.lambda_handler(
        {
            "requestContext": {"http": {"method": "GET"}},
            "queryStringParameters": {"sessionId": "contains spaces"},
        },
        FakeContext(),
    )

    assert result["statusCode"] == 400
    assert table.items == []


def test_only_directly_used_sources_are_returned(monkeypatch):
    class TwoSourceKnowledgeBase:
        def retrieve(self, **kwargs):
            return {
                "retrievalResults": [
                    {
                        "content": {"text": "Unrelated overview."},
                        "metadata": {
                            "source_url": "https://learn.microsoft.com/overview",
                            "title": "Overview",
                        },
                    },
                    {
                        "content": {"text": "Create a tool from the Tools page."},
                        "metadata": {
                            "source_url": "https://learn.microsoft.com/tools",
                            "title": "Tools",
                        },
                    },
                ]
            }

    class SecondSourceModel:
        def converse(self, **kwargs):
            return {
                "output": {
                    "message": {
                        "content": [
                            {
                                "text": (
                                    "ANSWER: Select New tool on the Tools page.\n"
                                    "SOURCES: 2"
                                )
                            }
                        ]
                    }
                }
            }

    monkeypatch.setattr(handler, "BEDROCK_KB", TwoSourceKnowledgeBase())
    monkeypatch.setattr(handler, "BEDROCK_RUNTIME", SecondSourceModel())
    monkeypatch.setattr(handler, "HISTORY_TABLE", FakeTable())

    result = handler.lambda_handler(
        {
            "body": json.dumps(
                {
                    "sessionId": "session-123",
                    "message": "How do I create an action?",
                }
            )
        },
        FakeContext(),
    )

    body = json.loads(result["body"])
    assert body["citations"] == [
        {
            "title": "Tools",
            "url": "https://learn.microsoft.com/tools",
        }
    ]


def test_unsupported_answer_has_no_citations(monkeypatch):
    class UnsupportedModel:
        def converse(self, **kwargs):
            return {
                "output": {
                    "message": {
                        "content": [
                            {
                                "text": (
                                    "ANSWER: The available documentation does "
                                    "not provide enough information.\n"
                                    "SOURCES: NONE"
                                )
                            }
                        ]
                    }
                }
            }

    monkeypatch.setattr(handler, "BEDROCK_KB", FakeKnowledgeBaseRuntime())
    monkeypatch.setattr(handler, "BEDROCK_RUNTIME", UnsupportedModel())
    monkeypatch.setattr(handler, "HISTORY_TABLE", FakeTable())

    result = handler.lambda_handler(
        {
            "body": json.dumps(
                {
                    "sessionId": "session-123",
                    "message": "Unsupported question",
                }
            )
        },
        FakeContext(),
    )

    assert json.loads(result["body"])["citations"] == []


def test_invalid_session_is_rejected(monkeypatch):
    knowledge_base = FakeKnowledgeBaseRuntime()
    monkeypatch.setattr(handler, "BEDROCK_KB", knowledge_base)

    result = handler.lambda_handler(
        {
            "body": json.dumps(
                {"sessionId": "contains spaces", "message": "Question"}
            )
        },
        FakeContext(),
    )

    assert result["statusCode"] == 400
    assert knowledge_base.calls == []


def test_invalid_json_is_rejected():
    result = handler.lambda_handler({"body": "{"}, FakeContext())
    assert result["statusCode"] == 400


def test_no_retrieval_results_returns_grounded_fallback(monkeypatch):
    class EmptyKnowledgeBase:
        def retrieve(self, **kwargs):
            return {"retrievalResults": []}

    class ModelMustNotRun:
        def converse(self, **kwargs):
            raise AssertionError("Converse must not run without source context")

    table = FakeTable()
    monkeypatch.setattr(handler, "BEDROCK_KB", EmptyKnowledgeBase())
    monkeypatch.setattr(handler, "BEDROCK_RUNTIME", ModelMustNotRun())
    monkeypatch.setattr(handler, "HISTORY_TABLE", table)

    result = handler.lambda_handler(
        {
            "body": json.dumps(
                {
                    "sessionId": "session-123",
                    "message": "Question outside the corpus",
                }
            )
        },
        FakeContext(),
    )

    assert result["statusCode"] == 200
    body = json.loads(result["body"])
    assert "does not provide enough information" in body["answer"]
    assert body["citations"] == []
