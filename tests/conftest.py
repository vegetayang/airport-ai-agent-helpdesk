import pytest


@pytest.fixture(autouse=True)
def disable_lightrag_by_default(monkeypatch):
    monkeypatch.setenv("LIGHTRAG_ENABLED", "false")
