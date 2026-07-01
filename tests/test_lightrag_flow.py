from backend.agent import agent
from backend.lightrag_client import lightrag_client


class FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200) -> None:
        self.payload = payload
        self.status_code = status_code

    def json(self) -> dict:
        return self.payload


def contains_cjk(text: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in text)


def test_lightrag_success_is_default_retrieval(monkeypatch):
    def fake_query(question: str, language: str) -> dict:
        return {
            "answer": "Taxi stands are outside the arrivals hall.",
            "retrieved_context": [
                {
                    "title": "LightRAG Taxi",
                    "category": "transport",
                    "content": "Taxi stands are outside arrivals.",
                    "score": 0.91,
                }
            ],
        }

    monkeypatch.setenv("LIGHTRAG_ENABLED", "true")
    monkeypatch.setattr(lightrag_client, "query", fake_query)

    result = agent.run("Where is the taxi stand?", preferred_language="en")

    assert result["retrieval_source"] == "lightrag"
    assert result["escalate"] is False
    assert "LightRAG" in result["answer"]
    assert result["retrieved_context"][0]["title"] == "LightRAG Taxi"


def test_lightrag_failure_falls_back_to_local_rag(monkeypatch):
    monkeypatch.setenv("LIGHTRAG_ENABLED", "true")
    monkeypatch.setattr(lightrag_client, "query", lambda question, language: None)

    result = agent.run("Where is the taxi stand?", preferred_language="en")

    assert result["retrieval_source"] == "local_rag_fallback"
    assert result["category"] == "transport"
    assert result["escalate"] is False
    assert result["retrieved_context"][0]["title"] == "Taxi Stand"


def test_lightrag_no_relevant_context_message_falls_back(monkeypatch):
    def fake_post(*args, **kwargs) -> FakeResponse:
        return FakeResponse({"response": "No relevant context found for the query.", "references": [], "chunks": []})

    monkeypatch.setenv("LIGHTRAG_ENABLED", "true")
    monkeypatch.setattr("backend.lightrag_client.requests.post", fake_post)

    result = agent.run("Where is the taxi stand?", preferred_language="en")

    assert result["retrieval_source"] == "local_rag_fallback"
    assert "No relevant context found" not in result["answer"]
    assert result["retrieved_context"]
    assert result["retrieved_context"][0]["title"] == "Taxi Stand"
    assert "retrieve_airport_knowledge -> LightRAG empty result, fallback to local RAG" in result["agent_trace"]


def test_lightrag_empty_answer_and_empty_context_falls_back(monkeypatch):
    def fake_post(*args, **kwargs) -> FakeResponse:
        return FakeResponse({"answer": "", "references": [], "chunks": [], "context": []})

    monkeypatch.setenv("LIGHTRAG_ENABLED", "true")
    monkeypatch.setattr("backend.lightrag_client.requests.post", fake_post)

    result = agent.run("Where is the taxi stand?", preferred_language="en")

    assert result["retrieval_source"] == "local_rag_fallback"
    assert result["retrieved_context"]
    assert "No relevant context found" not in result["answer"]


def test_lightrag_valid_answer_without_context_is_success(monkeypatch):
    def fake_post(*args, **kwargs) -> FakeResponse:
        return FakeResponse({"answer": "Taxi stands are located outside the arrivals hall.", "references": []})

    monkeypatch.setenv("LIGHTRAG_ENABLED", "true")
    monkeypatch.setattr("backend.lightrag_client.requests.post", fake_post)

    result = agent.run("Where is the taxi stand?", preferred_language="en")

    assert result["retrieval_source"] == "lightrag"
    assert result["retrieved_context"] == []
    assert "Taxi stands are located outside" in result["answer"]


def test_lightrag_disabled_uses_local_rag(monkeypatch):
    monkeypatch.setenv("LIGHTRAG_ENABLED", "false")

    result = agent.run("Where is the nearest toilet?", preferred_language="en")

    assert result["retrieval_source"] == "local_rag"
    assert result["category"] == "facilities"
    assert result["escalate"] is False


def test_escalation_takes_priority_over_lightrag(monkeypatch):
    def unexpected_query(question: str, language: str) -> dict:
        raise AssertionError("LightRAG should not be called for escalation cases")

    monkeypatch.setenv("LIGHTRAG_ENABLED", "true")
    monkeypatch.setattr(lightrag_client, "query", unexpected_query)

    questions = [
        ("I lost my passport. What should I do?", "en"),
        ("I feel unwell and need help.", "en"),
        ("\u6211\u7684\u62a4\u7167\u4e22\u4e86\uff0c\u5e94\u8be5\u600e\u4e48\u529e\uff1f", "zh"),
    ]

    for question, language in questions:
        result = agent.run(question, preferred_language=language)
        assert result["escalate"] is True
        assert result["retrieval_source"] == "none"


def test_chinese_local_fallback_still_answers_in_chinese(monkeypatch):
    monkeypatch.setenv("LIGHTRAG_ENABLED", "true")
    monkeypatch.setattr(lightrag_client, "query", lambda question, language: None)

    result = agent.run("\u51fa\u79df\u8f66\u4e58\u8f66\u70b9\u5728\u54ea\u91cc\uff1f", preferred_language="zh")

    assert result["retrieval_source"] == "local_rag_fallback"
    assert result["escalate"] is False
    assert contains_cjk(result["answer"]) is True
    assert "\u00e6" not in result["answer"]
    assert "\u00e5" not in result["answer"]
    assert "\u00e7" not in result["answer"]
