import json
import os
import re
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "airport_knowledge.json"


def _load_knowledge() -> List[Dict]:
    with DATA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


KNOWLEDGE = _load_knowledge()


def detect_language(text: str, preferred: str = "auto") -> str:
    if preferred in {"en", "zh"}:
        return preferred
    if re.search(r"[\u4e00-\u9fff]", text):
        return "zh"
    return "en"


def tokenize(text: str) -> List[str]:
    text = text.lower()
    english = re.findall(r"[a-z0-9]+", text)
    chinese = re.findall(r"[\u4e00-\u9fff]+", text)
    # Keep both phrase-like Chinese chunks and single chars for rough matching.
    chars = []
    for chunk in chinese:
        chars.extend(list(chunk))
    return english + chinese + chars


def retrieve(question: str, language: str = "en", top_k: int = 3) -> List[Dict]:
    q_tokens = set(tokenize(question))
    scored = []

    for item in KNOWLEDGE:
        tags = item.get("tags", [])
        haystack = " ".join([
            item.get("title", ""),
            item.get("category", ""),
            " ".join(tags),
            item.get("content_en", ""),
            item.get("content_zh", ""),
        ]).lower()

        tag_score = 0
        for tag in tags:
            tag_lower = tag.lower()
            if tag_lower in question.lower():
                tag_score += 8
            elif any(token and len(token) > 1 and token in tag_lower for token in q_tokens):
                tag_score += 1

        content_score = sum(1 for token in q_tokens if token and len(token) > 1 and token in haystack)
        score = float(tag_score * 2 + content_score)

        if score > 0:
            scored.append({
                "title": item["title"],
                "category": item["category"],
                "content": item["content_zh"] if language == "zh" else item["content_en"],
                "score": min(score / 20.0, 1.0),
            })

    scored.sort(key=lambda x: x["score"], reverse=True)
    if not scored:
        fallback = next(item for item in KNOWLEDGE if item["title"] == "Information Counter")
        return [{
            "title": fallback["title"],
            "category": fallback["category"],
            "content": fallback["content_zh"] if language == "zh" else fallback["content_en"],
            "score": 0.2,
        }]
    return scored[:top_k]


def classify_question(question: str, language: str = "en") -> str:
    items = retrieve(question, language=language, top_k=1)
    if not items:
        return "general"
    return items[0]["category"]


def confidence_from_retrieval(items: List[Dict]) -> float:
    if not items:
        return 0.2
    top = items[0]["score"]
    if top >= 0.8:
        return 0.88
    if top >= 0.5:
        return 0.72
    if top >= 0.3:
        return 0.55
    return 0.35
