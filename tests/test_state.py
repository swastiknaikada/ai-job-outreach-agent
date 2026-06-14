# tests/test_state.py
from app.state import Lead, new_state

def test_lead_defaults():
    lead = Lead(company="Acme", title="Data Analyst")
    assert lead.company == "Acme"
    assert lead.hr_email is None
    assert lead.status == "new"

def test_new_state_shape():
    s = new_state(skills="Python, SQL", location="Pune",
                  provider="opencode", api_key="k", model="m")
    assert s["skills"] == "Python, SQL"
    assert s["leads"] == []
    assert s["current_index"] == 0
    assert s["provider"] == "opencode"
    assert s["done"] is False
