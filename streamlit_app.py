import os
from typing import Dict

import requests
import streamlit as st

from backend.agent import agent
from backend.analytics import analytics_store


API_URL = os.getenv("AIRPORT_HELPDESK_API_URL", "http://localhost:8000")

TEXT = {
    "en": {
        "page_title": "Airport AI Helpdesk",
        "title": "Airport AI Helpdesk Assistant",
        "caption": "AI-powered passenger support prototype with RAG-lite retrieval and controlled human escalation.",
        "language_label": "Language",
        "demo_questions": "Demo Questions",
        "analytics": "Analytics",
        "total_enquiries": "Total enquiries",
        "escalations": "Escalations",
        "category_counts": "Category counts",
        "no_enquiries": "No enquiries yet.",
        "passenger_chat": "Passenger Chat",
        "category": "Category",
        "confidence": "Confidence",
        "escalate": "Escalate",
        "retrieval_source": "Retrieval Source",
        "show_technical_details": "Show technical details",
        "escalation_notice": "This case may require human or video concierge assistance.",
        "yes": "Yes",
        "no": "No",
        "agent_trace": "Agent trace",
        "retrieved_context": "Retrieved context",
        "chat_placeholder": "Ask an airport question...",
        "prototype_note": (
            "Prototype note: this app uses sample airport knowledge. It does not connect to live flight systems, "
            "real airport maps, emergency services, paid LLM APIs, or production video concierge infrastructure."
        ),
        "examples": [
            "Where is the taxi stand?",
            "How do I get to baggage claim?",
            "Where is the nearest toilet?",
            "How do I transfer to another terminal?",
            "How do I get to the MRT?",
            "I lost my passport. What should I do?",
            "I feel unwell and need medical help.",
            "I want to make a complaint.",
            "I need wheelchair special assistance.",
        ],
    },
    "zh": {
        "page_title": "\u673a\u573a AI \u5e2e\u52a9\u53f0",
        "title": "\u673a\u573a AI \u5e2e\u52a9\u53f0\u52a9\u624b",
        "caption": "\u57fa\u4e8e\u672c\u5730\u673a\u573a\u77e5\u8bc6\u5e93\u7684\u65c5\u5ba2\u95ee\u7b54\u539f\u578b\uff0c\u652f\u6301\u53d7\u63a7\u5de5\u4f5c\u6d41\u548c\u4eba\u5de5/\u89c6\u9891\u5347\u7ea7\u3002",
        "language_label": "\u8bed\u8a00",
        "demo_questions": "\u793a\u4f8b\u95ee\u9898",
        "analytics": "\u6570\u636e\u770b\u677f",
        "total_enquiries": "\u603b\u54a8\u8be2\u6570",
        "escalations": "\u4eba\u5de5\u5347\u7ea7\u6570",
        "category_counts": "\u5206\u7c7b\u7edf\u8ba1",
        "no_enquiries": "\u6682\u65e0\u54a8\u8be2\u3002",
        "passenger_chat": "\u65c5\u5ba2\u5bf9\u8bdd",
        "category": "\u5206\u7c7b",
        "confidence": "\u7f6e\u4fe1\u5ea6",
        "escalate": "\u5347\u7ea7",
        "retrieval_source": "\u68c0\u7d22\u6765\u6e90",
        "show_technical_details": "\u663e\u793a\u6280\u672f\u7ec6\u8282",
        "escalation_notice": "\u8be5\u95ee\u9898\u53ef\u80fd\u9700\u8981\u4eba\u5de5\u6216\u89c6\u9891\u5ba2\u670d\u534f\u52a9\u3002",
        "yes": "\u662f",
        "no": "\u5426",
        "agent_trace": "\u5de5\u4f5c\u6d41\u8ddf\u8e2a",
        "retrieved_context": "\u68c0\u7d22\u5230\u7684\u77e5\u8bc6",
        "chat_placeholder": "\u8bf7\u8f93\u5165\u673a\u573a\u76f8\u5173\u95ee\u9898...",
        "prototype_note": (
            "\u539f\u578b\u8bf4\u660e\uff1a\u672c\u5e94\u7528\u4f7f\u7528\u793a\u4f8b\u673a\u573a\u77e5\u8bc6\u5e93\uff0c"
            "\u4e0d\u8fde\u63a5\u5b9e\u65f6\u822a\u73ed\u7cfb\u7edf\u3001\u771f\u5b9e\u673a\u573a\u5730\u56fe\u3001\u7d27\u6025\u670d\u52a1\u3001"
            "\u4ed8\u8d39 LLM API \u6216\u751f\u4ea7\u7ea7\u89c6\u9891\u5ba2\u670d\u7cfb\u7edf\u3002"
        ),
        "examples": [
            "\u51fa\u79df\u8f66\u4e58\u8f66\u70b9\u5728\u54ea\u91cc\uff1f",
            "\u6211\u5728\u54ea\u91cc\u9886\u53d6\u884c\u674e\uff1f",
            "\u6700\u8fd1\u7684\u5395\u6240\u5728\u54ea\u91cc\uff1f",
            "\u6211\u600e\u4e48\u6362\u4e58\u5230\u53e6\u4e00\u4e2a\u822a\u7ad9\u697c\uff1f",
            "\u6211\u600e\u4e48\u53bb MRT\uff1f",
            "\u6211\u7684\u62a4\u7167\u4e22\u4e86\uff0c\u5e94\u8be5\u600e\u4e48\u529e\uff1f",
            "\u6211\u8eab\u4f53\u4e0d\u8212\u670d\uff0c\u9700\u8981\u533b\u7597\u5e2e\u52a9\u3002",
            "\u6211\u60f3\u6295\u8bc9\u3002",
            "\u6211\u9700\u8981\u8f6e\u6905\u548c\u7279\u6b8a\u534f\u52a9\u3002",
        ],
    },
}

CATEGORY_LABELS_ZH = {
    "transport": "\u4ea4\u901a",
    "baggage": "\u884c\u674e",
    "facilities": "\u8bbe\u65bd",
    "wayfinding": "\u8def\u7ebf\u6307\u5f15",
    "escalation": "\u4eba\u5de5\u534f\u52a9",
    "general": "\u4e00\u822c\u54a8\u8be2",
    "services": "\u670d\u52a1",
    "flight_info": "\u822a\u73ed\u4fe1\u606f",
}

RETRIEVAL_SOURCE_LABELS = {
    "en": {
        "lightrag": "LightRAG",
        "local_rag_fallback": "Local RAG fallback",
        "local_rag": "Local RAG",
        "none": "None",
    },
    "zh": {
        "lightrag": "LightRAG",
        "local_rag_fallback": "\u672c\u5730 RAG \u5907\u7528\u68c0\u7d22",
        "local_rag": "\u672c\u5730 RAG",
        "none": "\u65e0",
    },
}


def display_category(category: str, language: str) -> str:
    if language == "zh":
        return CATEGORY_LABELS_ZH.get(category, category)
    return category


def display_category_counts(category_counts: Dict[str, int], language: str) -> Dict[str, int]:
    return {display_category(category, language): count for category, count in category_counts.items()}


def display_retrieval_source(source: str, language: str) -> str:
    return RETRIEVAL_SOURCE_LABELS.get(language, RETRIEVAL_SOURCE_LABELS["en"]).get(source, source)


def newest_turns_first(messages: list[Dict]) -> list[list[Dict]]:
    turns: list[list[Dict]] = []
    current_turn: list[Dict] = []

    for msg in messages:
        if msg.get("role") == "user" and current_turn:
            turns.append(current_turn)
            current_turn = [msg]
        else:
            current_turn.append(msg)

    if current_turn:
        turns.append(current_turn)

    return list(reversed(turns))


def call_backend(question: str, language: str) -> Dict:
    try:
        response = requests.post(
            f"{API_URL}/api/chat",
            json={"question": question, "language": language},
            timeout=4,
        )
        response.raise_for_status()
        return response.json()
    except Exception:
        # Local fallback keeps the prototype usable without a separate backend process.
        result = agent.run(question, preferred_language=language)
        analytics_store.record(result["category"], result["escalate"])
        return result


def record_local(result: Dict) -> None:
    st.session_state.local_total += 1
    category = result.get("category", "general")
    st.session_state.local_categories[category] = st.session_state.local_categories.get(category, 0) + 1
    if result.get("escalate"):
        st.session_state.local_escalations += 1


st.set_page_config(page_title=TEXT["en"]["page_title"], page_icon=":airplane:", layout="wide")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "local_total" not in st.session_state:
    st.session_state.local_total = 0
if "local_categories" not in st.session_state:
    st.session_state.local_categories = {}
if "local_escalations" not in st.session_state:
    st.session_state.local_escalations = 0

language_label = st.sidebar.selectbox("Language / \u8bed\u8a00", ["English", "\u4e2d\u6587"])
language = "zh" if language_label == "\u4e2d\u6587" else "en"
labels = TEXT[language]
show_technical_details = st.sidebar.checkbox(labels["show_technical_details"], value=False)

st.title(labels["title"])
st.caption(labels["caption"])

left, right = st.columns([2, 1])

with right:
    st.subheader(labels["demo_questions"])
    for index, q in enumerate(labels["examples"]):
        if st.button(q, key=f"demo_{language}_{index}", use_container_width=True):
            st.session_state.pending_question = q

    st.divider()
    st.subheader(labels["analytics"])
    st.metric(labels["total_enquiries"], st.session_state.local_total)
    st.metric(labels["escalations"], st.session_state.local_escalations)
    st.write(labels["category_counts"])
    if st.session_state.local_categories:
        st.json(display_category_counts(st.session_state.local_categories, language))
    else:
        st.caption(labels["no_enquiries"])

with left:
    st.subheader(labels["passenger_chat"])

    for turn in newest_turns_first(st.session_state.messages):
        for msg in turn:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])
                if msg["role"] == "assistant" and msg.get("meta"):
                    meta = msg["meta"]
                    if meta.get("escalate"):
                        st.warning(labels["escalation_notice"])
                    if show_technical_details:
                        cols = st.columns(4)
                        cols[0].metric(labels["category"], display_category(meta.get("category", "-"), language))
                        cols[1].metric(labels["confidence"], f"{meta.get('confidence', 0):.2f}")
                        cols[2].metric(labels["escalate"], labels["yes"] if meta.get("escalate") else labels["no"])
                        cols[3].metric(
                            labels["retrieval_source"],
                            display_retrieval_source(meta.get("retrieval_source", "none"), language),
                        )
                        with st.expander(labels["agent_trace"]):
                            for step in meta.get("agent_trace", []):
                                st.write(f"- {step}")
                        with st.expander(labels["retrieved_context"]):
                            for item in meta.get("retrieved_context", []):
                                item_category = display_category(item["category"], language)
                                st.markdown(f"**{item['title']}** - {item_category} - score {item['score']:.2f}")
                                st.write(item["content"])

    question = st.chat_input(labels["chat_placeholder"])
    if "pending_question" in st.session_state:
        question = st.session_state.pop("pending_question")

    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        result = call_backend(question, language)
        record_local(result)
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": result["answer"],
                "meta": result,
            }
        )
        st.rerun()

st.divider()
st.caption(labels["prototype_note"])
