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
