# tests/test_graph.py
from app import graph as graph_mod
from app.state import new_state
from app.nodes import scrape, find_email, tailor, write, send, rescrape


def test_graph_runs_end_to_end(monkeypatch, sample_resumes, fake_llm):
    monkeypatch.setattr(scrape, "search_leads", lambda *a, **k: [
        {"company": "Acme", "title": "Data Analyst", "location": "Pune",
         "url": "u", "description": "Power BI SQL", "raw_text": "apply hr@acme.io"},
        {"company": "NoMail", "title": "DA", "location": "Pune",
         "url": "u2", "description": "d", "raw_text": "no contact"},
    ])
    monkeypatch.setattr(rescrape, "search_leads", lambda *a, **k: [])
    monkeypatch.setattr(tailor, "get_llm", lambda *a, **k: fake_llm)
    monkeypatch.setattr(tailor, "RESUMES_DIR", sample_resumes)
    monkeypatch.setattr(write, "get_llm", lambda *a, **k:
                        type("L", (), {"invoke": lambda self, p:
                            type("R", (), {"content": "Subject: Hi\n\nBody here"})()})())
    monkeypatch.setattr(send, "send_email", lambda **kw: True)

    app = graph_mod.build_graph()
    s = new_state("Python", "Pune", "opencode", "k", "m", run_id="rg", target_emails=2)
    final = app.invoke(s, config={"recursion_limit": 100})

    statuses = [l.status for l in final["leads"]]
    assert "sent" in statuses
    assert "skipped" in statuses
    assert final["done"] is True
