from app.toolkit import scrapers


def test_search_leads_parses_results(monkeypatch):
    fake_json = {"jobs": [
        {"company_name": "Acme", "title": "Data Analyst",
         "candidate_required_location": "Remote", "url": "http://x", "description": "Python SQL"}
    ]}

    class FakeResp:
        def raise_for_status(self): pass
        def json(self): return fake_json

    def fake_get(url, params=None, timeout=None, headers=None):
        return FakeResp()

    monkeypatch.setattr(scrapers.httpx, "get", fake_get)
    leads = scrapers.search_leads("Python", "Remote", limit=5)
    assert len(leads) >= 1
    assert leads[0]["company"] == "Acme"
    assert leads[0]["title"] == "Data Analyst"


from app.nodes import scrape as scrape_node
from app.state import new_state
from app import events


def test_scrape_node_fills_leads(monkeypatch):
    monkeypatch.setattr(scrape_node, "search_leads",
                        lambda skills, location, limit=10, **kw: [
                            {"company": "Acme", "title": "DA", "location": "Pune",
                             "url": "u", "description": "d", "raw_text": "r"}])
    s = new_state("Python", "Pune", "opencode", "k", "m", run_id="r1")
    events.reset("r1")
    out = scrape_node.scrape_leads(s)
    assert len(out["leads"]) == 1
    assert out["leads"][0].company == "Acme"
