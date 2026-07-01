import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.agent import agent
from backend.main import app


BAD_MOJIBAKE_CHARS = ("\u00e6", "\u00e5", "\u00e7")


def assert_no_mojibake(text: str) -> None:
    for char in BAD_MOJIBAKE_CHARS:
        assert char not in text


def test_airport_knowledge_file_contains_real_utf8_chinese():
    raw = Path("data/airport_knowledge.json").read_text(encoding="utf-8")
    assert_no_mojibake(raw)
    assert "出租车" in raw
    assert "到达大厅" in raw

    data = json.loads(raw)
    taxi = next(item for item in data if item["title"] == "Taxi Stand")
    assert "出租车" in taxi["content_zh"]
    assert "到达大厅" in taxi["content_zh"]


def test_chinese_taxi_agent_answer_and_context_are_not_mojibake():
    result = agent.run("出租车乘车点在哪里？", preferred_language="zh")

    assert result["escalate"] is False
    assert result["retrieval_source"] in {"local_rag", "local_rag_fallback"}
    assert "出租车" in result["answer"]
    assert "到达大厅" in result["answer"] or "指示牌" in result["answer"]
    assert_no_mojibake(result["answer"])
    assert result["retrieved_context"]
    assert_no_mojibake(result["retrieved_context"][0]["content"])


def test_chinese_taxi_api_response_decodes_to_normal_chinese():
    client = TestClient(app)
    response = client.post(
        "/api/chat",
        json={"question": "出租车乘车点在哪里？", "language": "zh"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["escalate"] is False
    assert body["retrieval_source"] in {"local_rag", "local_rag_fallback"}
    assert "出租车" in body["answer"]
    assert "到达大厅" in body["answer"] or "指示牌" in body["answer"]
    assert_no_mojibake(body["answer"])
    assert body["retrieved_context"]
    assert_no_mojibake(body["retrieved_context"][0]["content"])
