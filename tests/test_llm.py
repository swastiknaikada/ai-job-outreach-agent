# tests/test_llm.py
import pytest
from app import llm

def test_opencode_builds_openai_client(monkeypatch):
    captured = {}
    class FakeChatOpenAI:
        def __init__(self, **kw): captured.update(kw)
    monkeypatch.setattr(llm, "ChatOpenAI", FakeChatOpenAI)
    llm.get_llm("opencode", "sk-test", "deepseek-v4-flash-free")
    assert captured["base_url"] == "https://opencode.ai/zen/v1"
    assert captured["api_key"] == "sk-test"
    assert captured["model"] == "deepseek-v4-flash-free"

def test_unknown_provider_raises():
    with pytest.raises(ValueError):
        llm.get_llm("banana", "k", "m")

def test_missing_key_raises():
    with pytest.raises(ValueError):
        llm.get_llm("opencode", "", "m")
