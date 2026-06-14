# tests/test_nodes_write.py
from app.nodes import write as write_node
from app.state import new_state, Lead


def test_write_node_sets_subject_and_body(monkeypatch, fake_llm):
    fake_llm._reply = "Subject: Data Analyst application\n\nHi, I'd love to apply. Thanks, Me"
    monkeypatch.setattr(write_node, "get_llm", lambda *a, **k: fake_llm)
    s = new_state("Python", "Pune", "opencode", "k", "m", run_id="rw")
    s["leads"] = [Lead(company="Acme", title="Data Analyst", hr_email="hr@acme.io")]
    s["current_index"] = 0
    out = write_node.write_email_node(s)
    lead = out["leads"][0]
    assert lead.email_subject.startswith("Data Analyst")
    assert "apply" in lead.email_body.lower()
    assert lead.status == "drafted"


def test_write_node_falls_back_on_llm_error(monkeypatch):
    class Boom:
        def invoke(self, *_): raise RuntimeError("down")
    monkeypatch.setattr(write_node, "get_llm", lambda *a, **k: Boom())
    s = new_state("Python", "Pune", "opencode", "k", "m", run_id="rw")
    s["leads"] = [Lead(company="Acme", title="Data Analyst", hr_email="hr@acme.io")]
    s["current_index"] = 0
    out = write_node.write_email_node(s)
    assert out["leads"][0].email_body  # template fallback produced something
