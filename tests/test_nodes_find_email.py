from app.toolkit import email_finder


def test_extract_email_from_text():
    txt = "Send CV to ravi.k@magnustechnol.com today"
    assert email_finder.extract_email_from_text(txt) == "ravi.k@magnustechnol.com"


def test_extract_returns_none_when_absent():
    assert email_finder.extract_email_from_text("no contact here") is None


def test_find_email_prefers_post_text(monkeypatch):
    # Hunter disabled (no key) -> falls back to post text regex
    monkeypatch.setattr(email_finder, "HUNTER_API_KEY", "")
    email = email_finder.find_email(company="Acme", raw_text="apply: hr@acme.io")
    assert email == "hr@acme.io"


from app.nodes import find_email as fe_node
from app.state import new_state, Lead


def _one_lead_state(raw):
    s = new_state("Python", "Pune", "opencode", "k", "m", run_id="rf")
    s["leads"] = [Lead(company="Acme", title="DA", raw_text=raw)]
    s["current_index"] = 0
    return s


def test_node_sets_email_when_found(monkeypatch):
    s = _one_lead_state("apply hr@acme.io")
    out = fe_node.find_email_node(s)
    assert out["leads"][0].hr_email == "hr@acme.io"


def test_router_skips_when_no_email():
    s = _one_lead_state("no email here")
    out = fe_node.find_email_node(s)
    assert fe_node.route_after_find(out) == "skip"


def test_router_proceeds_when_email():
    s = _one_lead_state("hr@acme.io")
    out = fe_node.find_email_node(s)
    assert fe_node.route_after_find(out) == "proceed"
