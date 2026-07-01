import os
from typing import Any, Dict, List, Optional

import requests


class LightRAGClient:
    NO_CONTEXT_MARKERS = (
        "no relevant context found",
        "no relevant context",
        "not found",
        "empty context",
    )

    def __init__(self) -> None:
        pass

    @property
    def url(self) -> str:
        return os.getenv("LIGHTRAG_URL", "http://localhost:9621").rstrip("/")

    @property
    def mode(self) -> str:
        return os.getenv("LIGHTRAG_MODE", "mix")

    @property
    def timeout(self) -> float:
        value = os.getenv("LIGHTRAG_TIMEOUT_SECONDS", "20")
        try:
            return float(value)
        except ValueError:
            return 20.0

    def is_enabled(self) -> bool:
        value = os.getenv("LIGHTRAG_ENABLED", "true").strip().lower()
        return value not in {"0", "false", "no", "off"}

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        api_key = os.getenv("LIGHTRAG_API_KEY")
        if api_key:
            headers["X-API-Key"] = api_key
        return headers

    def health_check(self) -> bool:
        if not self.is_enabled():
            return False
        for endpoint in ("/health", "/healthz"):
            try:
                response = requests.get(
                    f"{self.url}{endpoint}",
                    headers=self._headers(),
                    timeout=min(self.timeout, 5.0),
                )
                if 200 <= response.status_code < 300:
                    return True
            except requests.RequestException:
                continue
        return False

    def query(self, question: str, language: str) -> Optional[dict]:
        if not self.is_enabled():
            return None

        payload = {
            "query": question,
            "mode": self.mode,
            "include_references": True,
            "include_chunk_content": True,
        }

        try:
            response = requests.post(
                f"{self.url}/query",
                json=payload,
                headers=self._headers(),
                timeout=self.timeout,
            )
            if not 200 <= response.status_code < 300:
                return None
            data = response.json()
        except (requests.RequestException, ValueError):
            return None

        parsed = self._parse_query_response(data, language)
        if not self._has_effective_result(parsed):
            return None
        return parsed

    def insert_text(self, title: str, content: str) -> Optional[dict]:
        if not self.is_enabled():
            return None

        payload = {
            "text": content,
            "file_source": title,
        }
        try:
            response = requests.post(
                f"{self.url}/documents/text",
                json=payload,
                headers=self._headers(),
                timeout=self.timeout,
            )
            if not 200 <= response.status_code < 300:
                return None
            return response.json()
        except (requests.RequestException, ValueError):
            return None

    def _parse_query_response(self, data: Any, language: str) -> dict:
        if isinstance(data, str):
            return {
                "answer": data,
                "retrieved_context": [],
                "raw": data,
            }
        if not isinstance(data, dict):
            return {
                "answer": "",
                "retrieved_context": [],
                "raw": data,
            }

        answer = self._extract_answer(data)
        context_items = self._extract_context(data, language)
        references = self._extract_raw_list(data, ("references", "sources"))
        chunks = self._extract_raw_list(data, ("chunks", "context", "contexts"))
        return {
            "answer": answer,
            "context": context_items,
            "references": references,
            "chunks": chunks,
            "retrieved_context": context_items,
            "raw": data,
        }

    def _has_effective_result(self, parsed: Dict[str, Any]) -> bool:
        answer = str(parsed.get("answer") or "").strip()
        context_items = parsed.get("retrieved_context") or []
        references = parsed.get("references") or []
        chunks = parsed.get("chunks") or []

        if answer and not self._is_no_context_answer(answer):
            return True
        if context_items:
            return True
        if references:
            return True
        if chunks:
            return True
        return False

    def _is_no_context_answer(self, answer: str) -> bool:
        normalized = " ".join(answer.strip().lower().split())
        if not normalized:
            return True
        return any(marker in normalized for marker in self.NO_CONTEXT_MARKERS)

    def _extract_answer(self, data: Dict[str, Any]) -> str:
        for key in ("response", "answer", "result", "content", "message"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
            if isinstance(value, dict):
                nested = self._extract_answer(value)
                if nested:
                    return nested
        return ""

    def _extract_context(self, data: Dict[str, Any], language: str) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        for key in ("references", "chunks", "context", "contexts", "sources"):
            value = data.get(key)
            items.extend(self._context_items_from_value(value, key, language))

        seen = set()
        unique_items: List[Dict[str, Any]] = []
        for item in items:
            marker = (item["title"], item["content"])
            if marker in seen:
                continue
            seen.add(marker)
            unique_items.append(item)
        return unique_items[:5]

    def _extract_raw_list(self, data: Dict[str, Any], keys: tuple[str, ...]) -> List[Any]:
        for key in keys:
            value = data.get(key)
            if isinstance(value, list):
                return [item for item in value if item]
            if isinstance(value, dict) and value:
                return [value]
            if isinstance(value, str) and value.strip():
                return [value.strip()]
        return []

    def _context_items_from_value(self, value: Any, key: str, language: str) -> List[Dict[str, Any]]:
        if value is None:
            return []
        if isinstance(value, str):
            text = value.strip()
            if not text:
                return []
            return [self._context_item("LightRAG context", "lightrag", text, 0.8)]
        if isinstance(value, dict):
            return [self._dict_to_context_item(value, key, language)]
        if isinstance(value, list):
            items = []
            for index, entry in enumerate(value):
                if isinstance(entry, dict):
                    items.append(self._dict_to_context_item(entry, f"{key} {index + 1}", language))
                elif isinstance(entry, str) and entry.strip():
                    items.append(self._context_item(f"LightRAG {key} {index + 1}", "lightrag", entry.strip(), 0.8))
            return items
        return []

    def _dict_to_context_item(self, value: Dict[str, Any], fallback_title: str, language: str) -> Dict[str, Any]:
        title = str(
            value.get("title")
            or value.get("file_source")
            or value.get("source")
            or value.get("file_path")
            or fallback_title
        )
        category = str(value.get("category") or value.get("type") or "lightrag")
        content_value = (
            value.get("content")
            or value.get("chunk_content")
            or value.get("text")
            or value.get("description")
            or value.get("summary")
            or ""
        )
        if not isinstance(content_value, str):
            content_value = str(content_value)
        score_value = value.get("score") or value.get("similarity") or value.get("weight") or 0.8
        try:
            score = float(score_value)
        except (TypeError, ValueError):
            score = 0.8
        return self._context_item(title, category, content_value, max(0.0, min(score, 1.0)))

    def _context_item(self, title: str, category: str, content: str, score: float) -> Dict[str, Any]:
        return {
            "title": title,
            "category": category,
            "content": content,
            "score": score,
        }


lightrag_client = LightRAGClient()
