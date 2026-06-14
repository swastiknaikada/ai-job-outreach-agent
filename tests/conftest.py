# tests/conftest.py
import pytest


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
