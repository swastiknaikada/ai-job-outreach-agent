# tests/conftest.py
import pytest


@pytest.fixture(autouse=True)
def _isolate_output_files(monkeypatch, tmp_path):
    """Keep tests from touching the real output/ files. Any test that sends an
    email or records a contact writes to a per-test tmp dir instead of the
    committed registry / send-log."""
    from app.toolkit import sent_registry, email_sender
    monkeypatch.setattr(sent_registry, "REGISTRY_PATH", tmp_path / "sent_registry.json")
    monkeypatch.setattr(email_sender, "LOG_PATH", tmp_path / "email_send_log.json")


class FakeLLM:
    """Stand-in for a LangChain chat model. Returns a queued response."""
    def __init__(self, reply="FAKE"):
        self._reply = reply
        self.calls = []

    def invoke(self, messages):
        self.calls.append(messages)
        class R: pass
        r = R(); r.content = self._reply
        return r


@pytest.fixture
def fake_llm():
    return FakeLLM()


@pytest.fixture
def sample_resumes(tmp_path):
    a = tmp_path / "data_analyst.html"
    a.write_text("<html><body>Data Analyst. Python SQL Power BI. Summary line.</body></html>")
    b = tmp_path / "ml_engineer.html"
    b.write_text("<html><body>ML Engineer. TensorFlow PyTorch. Summary line.</body></html>")
    return tmp_path
