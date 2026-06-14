# tests/test_nodes_tailor.py
from app.nodes import tailor as tailor_node
from app.state import new_state, Lead


def test_tailor_node_sets_resume_path(monkeypatch, sample_resumes, fake_llm):
    monkeypatch.setattr(tailor_node, "get_llm", lambda *a, **k: fake_llm)
    monkeypatch.setattr(tailor_node, "RESUMES_DIR", sample_resumes)
    s = new_state("Python", "Pune", "opencode", "k", "m", run_id="rt")
    s["leads"] = [Lead(company="Acme", title="Data Analyst", description="Power BI SQL")]
    s["current_index"] = 0
    out = tailor_node.tailor_resume_node(s)
    assert out["leads"][0].resume_path is not None


def test_tailor_node_handles_no_resumes(monkeypatch, tmp_path, fake_llm):
    monkeypatch.setattr(tailor_node, "get_llm", lambda *a, **k: fake_llm)
    monkeypatch.setattr(tailor_node, "RESUMES_DIR", tmp_path)
    s = new_state("Python", "Pune", "opencode", "k", "m", run_id="rt")
    s["leads"] = [Lead(company="Acme", title="DA")]
    s["current_index"] = 0
    out = tailor_node.tailor_resume_node(s)
    assert out["leads"][0].resume_path is None  # nothing to attach, but no crash
