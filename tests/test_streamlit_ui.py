from streamlit.testing.v1 import AppTest


def chat_texts(app: AppTest) -> list[str]:
    texts = []
    for message in app.chat_message:
        if len(message.markdown):
            texts.append(message.markdown[0].value)
    return texts


def test_chat_turns_render_newest_first(monkeypatch):
    monkeypatch.setenv("AIRPORT_HELPDESK_API_URL", "http://127.0.0.1:9")
    app = AppTest.from_file("streamlit_app.py")
    app.run(timeout=10)

    first_question = "Where is the taxi stand?"
    second_question = "How do I get to baggage claim?"

    app.button[0].click().run(timeout=10)
    app.button[1].click().run(timeout=10)

    texts = chat_texts(app)
    assert texts[0] == second_question
    assert "Baggage claim" in texts[1] or "baggage claim" in texts[1]
    assert texts[2] == first_question
    assert "Taxi" in texts[3] or "taxi" in texts[3]
    assert [expander.label for expander in app.expander] == []
    metric_labels = [metric.label for metric in app.metric]
    assert "Category" not in metric_labels
    assert "Confidence" not in metric_labels
    assert "Escalate" not in metric_labels
    assert "Retrieval Source" not in metric_labels


def test_show_technical_details_reveals_debug_panels(monkeypatch):
    monkeypatch.setenv("AIRPORT_HELPDESK_API_URL", "http://127.0.0.1:9")
    app = AppTest.from_file("streamlit_app.py")
    app.run(timeout=10)

    app.button[0].click().run(timeout=10)
    app.checkbox[0].set_value(True).run(timeout=10)

    metric_labels = [metric.label for metric in app.metric]
    assert "Category" in metric_labels
    assert "Confidence" in metric_labels
    assert "Escalate" in metric_labels
    assert "Retrieval Source" in metric_labels
    assert [expander.label for expander in app.expander] == ["Agent trace", "Retrieved context"]


def test_chinese_mode_maps_category_labels_when_details_enabled(monkeypatch):
    monkeypatch.setenv("AIRPORT_HELPDESK_API_URL", "http://127.0.0.1:9")
    app = AppTest.from_file("streamlit_app.py")
    app.run(timeout=10)

    app.selectbox[0].set_value("\u4e2d\u6587").run(timeout=10)
    app.button[0].click().run(timeout=10)
    app.checkbox[0].set_value(True).run(timeout=10)

    metric_values = [metric.value for metric in app.metric]
    assert "\u4ea4\u901a" in metric_values

    texts = chat_texts(app)
    assert texts[0] == "\u51fa\u79df\u8f66\u4e58\u8f66\u70b9\u5728\u54ea\u91cc\uff1f"
    assert any("\u89c6\u9891\u5ba2\u670d" in text or "\u673a\u573a\u77e5\u8bc6\u5e93" in text for text in texts)


def test_escalation_notice_shows_without_technical_details(monkeypatch):
    monkeypatch.setenv("AIRPORT_HELPDESK_API_URL", "http://127.0.0.1:9")
    app = AppTest.from_file("streamlit_app.py")
    app.run(timeout=10)

    app.button[5].click().run(timeout=10)

    assert [warning.value for warning in app.warning] == [
        "This case may require human or video concierge assistance."
    ]
    assert [expander.label for expander in app.expander] == []


def test_chinese_escalation_notice(monkeypatch):
    monkeypatch.setenv("AIRPORT_HELPDESK_API_URL", "http://127.0.0.1:9")
    app = AppTest.from_file("streamlit_app.py")
    app.run(timeout=10)

    app.selectbox[0].set_value("\u4e2d\u6587").run(timeout=10)
    app.button[5].click().run(timeout=10)

    assert app.warning[0].value == "\u8be5\u95ee\u9898\u53ef\u80fd\u9700\u8981\u4eba\u5de5\u6216\u89c6\u9891\u5ba2\u670d\u534f\u52a9\u3002"
