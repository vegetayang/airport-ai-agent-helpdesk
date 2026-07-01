import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.lightrag_client import lightrag_client  # noqa: E402


DATA_PATH = ROOT_DIR / "data" / "airport_knowledge.json"


def build_document(item: Dict[str, Any]) -> str:
    return "\n".join(
        [
            f"Title: {item.get('title', '')}",
            f"Category: {item.get('category', '')}",
            f"Tags: {', '.join(item.get('tags', []))}",
            "",
            "English Content:",
            item.get("content_en", ""),
            "",
            "Chinese Content:",
            item.get("content_zh", ""),
        ]
    )


def find_track_id(result: Optional[dict]) -> Optional[str]:
    if not isinstance(result, dict):
        return None
    for key in ("track_id", "id", "doc_id", "document_id"):
        value = result.get(key)
        if value:
            return str(value)
    data = result.get("data")
    if isinstance(data, dict):
        return find_track_id(data)
    return None


def poll_track_status(track_id: str) -> None:
    # HKUDS LightRAG exposes /documents/track_status/{track_id} in current server builds.
    # If this endpoint changes, insertion can still succeed; status polling is best effort.
    url = f"{lightrag_client.url}/documents/track_status/{track_id}"
    for attempt in range(1, 6):
        try:
            response = requests.get(url, headers=lightrag_client._headers(), timeout=5)
            if not 200 <= response.status_code < 300:
                print(f"Track status attempt {attempt}: HTTP {response.status_code}")
                return
            print(f"Track status attempt {attempt}: {response.text[:300]}")
            if any(word in response.text.lower() for word in ("done", "completed", "processed", "failed")):
                return
        except requests.RequestException as exc:
            print(f"Track status attempt {attempt} failed: {exc}")
            return
        time.sleep(2)


def main() -> int:
    if not DATA_PATH.exists():
        print(f"Knowledge file not found: {DATA_PATH}")
        return 1

    if not lightrag_client.is_enabled():
        print("LightRAG is disabled. Set LIGHTRAG_ENABLED=true before indexing.")
        return 1

    try:
        items = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Failed to read airport knowledge: {exc}")
        return 1

    inserted = 0
    for item in items:
        title = item.get("title", "Airport knowledge item")
        content = build_document(item)
        result = lightrag_client.insert_text(title=title, content=content)
        if result is None:
            print(f"Failed to insert: {title}. Check LIGHTRAG_URL, API key, LLM config, and embedding config.")
            return 1
        inserted += 1
        track_id = find_track_id(result)
        if track_id:
            print(f"Inserted {title}; track_id={track_id}")
            poll_track_status(track_id)
        else:
            print(f"Inserted {title}; response keys={list(result.keys()) if isinstance(result, dict) else type(result).__name__}")

    print(f"Completed LightRAG indexing for {inserted} airport knowledge item(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
