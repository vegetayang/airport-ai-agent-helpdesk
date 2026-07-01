from fastapi.testclient import TestClient

from backend.agent import agent
from backend.main import app


def contains_cjk(text: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in text)


def test_taxi_question_no_escalation():
    result = agent.run("Where is the taxi stand?", preferred_language="en")
    assert result["category"] == "transport"
    assert result["escalate"] is False
    assert "Taxi" in result["answer"] or "taxi" in result["answer"]
    assert contains_cjk(result["answer"]) is False


def test_baggage_question_uses_airport_knowledge():
    result = agent.run("How do I get to baggage claim?")
    assert result["category"] == "baggage"
    assert result["escalate"] is False
    assert result["retrieved_context"][0]["title"] == "Baggage Claim"


def test_toilet_question_uses_facilities_context():
    result = agent.run("Where is the nearest toilet?")
    assert result["category"] == "facilities"
    assert result["escalate"] is False


def test_terminal_transfer_question_uses_wayfinding_context():
    result = agent.run("How do I transfer to another terminal?")
    assert result["category"] == "wayfinding"
    assert result["escalate"] is False


def test_mrt_question_uses_transport_context():
    result = agent.run("How do I get to the MRT?")
    assert result["category"] == "transport"
    assert result["escalate"] is False
    assert result["retrieved_context"][0]["title"] == "MRT / Train to City"


def test_lost_passport_escalates():
    result = agent.run("I lost my passport. What should I do?")
    assert result["escalate"] is True
    assert result["escalation_reason"] is not None


def test_medical_emergency_escalates():
    result = agent.run("This is a medical emergency.")
    assert result["escalate"] is True
    assert "Medical" in result["escalation_reason"] or "Emergency" in result["escalation_reason"]


def test_security_complaint_special_assistance_escalate():
    for question in [
        "I have a security issue to report.",
        "I want to make a complaint.",
        "I need wheelchair special assistance.",
    ]:
        result = agent.run(question)
        assert result["escalate"] is True


def test_chinese_language_detection_and_mrt_retrieval():
    result = agent.run("\u8bf7\u95ee\u4ece\u5230\u8fbe\u5927\u5385\u600e\u4e48\u53bb MRT\uff1f")
    assert result["language"] == "zh"
    assert result["category"] == "transport"
    assert result["escalate"] is False
    assert contains_cjk(result["answer"]) is True


def test_chinese_taxi_question_answers_in_chinese():
    result = agent.run("\u51fa\u79df\u8f66\u4e58\u8f66\u70b9\u5728\u54ea\u91cc\uff1f", preferred_language="zh")
    assert result["language"] == "zh"
    assert result["category"] == "transport"
    assert result["escalate"] is False
    assert contains_cjk(result["answer"]) is True


def test_chinese_lost_passport_escalates_in_chinese():
    result = agent.run("\u6211\u7684\u62a4\u7167\u4e22\u4e86\uff0c\u5e94\u8be5\u600e\u4e48\u529e\uff1f", preferred_language="zh")
    assert result["language"] == "zh"
    assert result["escalate"] is True
    assert contains_cjk(result["answer"]) is True
    assert "\u89c6\u9891\u5ba2\u670d" in result["answer"]


def test_agent_trace_includes_controlled_workflow_steps():
    result = agent.run("Where is the taxi stand?")
    trace = "\n".join(result["agent_trace"])
    for step in [
        "detect_language",
        "classify_question",
        "retrieve_airport_knowledge",
        "estimate_confidence",
        "escalation_guard",
        "compose_answer",
    ]:
        assert step in trace


def test_health_and_chat_endpoint():
    client = TestClient(app)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    chat = client.post("/api/chat", json={"question": "Where is the taxi stand?", "language": "en"})
    assert chat.status_code == 200
    body = chat.json()
    assert body["category"] == "transport"
    assert body["escalate"] is False
    assert contains_cjk(body["answer"]) is False


def test_chat_endpoint_language_modes_and_escalation():
    client = TestClient(app)

    zh_normal = client.post(
        "/api/chat",
        json={
            "question": "\u51fa\u79df\u8f66\u4e58\u8f66\u70b9\u5728\u54ea\u91cc\uff1f",
            "language": "zh",
        },
    )
    assert zh_normal.status_code == 200
    zh_body = zh_normal.json()
    assert zh_body["escalate"] is False
    assert zh_body["category"] == "transport"
    assert contains_cjk(zh_body["answer"]) is True

    en_escalation = client.post(
        "/api/chat",
        json={"question": "I lost my passport. What should I do?", "language": "en"},
    )
    assert en_escalation.status_code == 200
    en_body = en_escalation.json()
    assert en_body["escalate"] is True
    assert "video concierge" in en_body["answer"].lower()

    zh_escalation = client.post(
        "/api/chat",
        json={
            "question": "\u6211\u7684\u62a4\u7167\u4e22\u4e86\uff0c\u5e94\u8be5\u600e\u4e48\u529e\uff1f",
            "language": "zh",
        },
    )
    assert zh_escalation.status_code == 200
    zh_escalation_body = zh_escalation.json()
    assert zh_escalation_body["escalate"] is True
    assert contains_cjk(zh_escalation_body["answer"]) is True
    assert "\u89c6\u9891\u5ba2\u670d" in zh_escalation_body["answer"]
