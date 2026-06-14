# tests/test_sent_registry.py
from app.toolkit import sent_registry
from app.state import Lead


def test_record_and_load_live(monkeypatch, tmp_path):
    monkeypatch.setattr(sent_registry, "REGISTRY_PATH", tmp_path / "reg.json")
    sent_registry.record_sent(email="HR@Acme.com ", company="Acme", url="u1", mode="live")
    emails = sent_registry.load_contacted_emails(live_only=True)
    assert "hr@acme.com" in emails           # normalized (lowercased, stripped)
    assert sent_registry.load_contacted_urls(live_only=True) == {"u1"}


def test_demo_sends_do_not_block(monkeypatch, tmp_path):
    monkeypatch.setattr(sent_registry, "REGISTRY_PATH", tmp_path / "reg.json")
    sent_registry.record_sent(email="hr@demo.com", company="Demo", mode="demo")
    assert sent_registry.load_contacted_emails(live_only=True) == set()
    assert "hr@demo.com" in sent_registry.load_contacted_emails(live_only=False)


def test_record_sent_empty_email_is_noop(monkeypatch, tmp_path):
    monkeypatch.setattr(sent_registry, "REGISTRY_PATH", tmp_path / "reg.json")
    sent_registry.record_sent(email="", company="Nope", mode="live")
    assert sent_registry.load_contacted_emails(live_only=False) == set()


def test_filter_uncontacted_drops_known(monkeypatch, tmp_path):
    monkeypatch.setattr(sent_registry, "REGISTRY_PATH", tmp_path / "reg.json")
    sent_registry.record_sent(email="hr@acme.com", company="Acme", url="u1", mode="live")
    leads = [
        Lead(company="Acme", title="DA", hr_email="hr@acme.com", url="u1"),   # dup by email+url
        Lead(company="Beta", title="DA", hr_email="hr@beta.com", url="u2"),   # new
        Lead(company="Acme2", title="DA", hr_email="x@new.com", url="u1"),    # dup by url only
    ]
    kept, dropped = sent_registry.filter_uncontacted(leads, live=True)
    assert dropped == 2
    assert [l.company for l in kept] == ["Beta"]


def test_filter_uncontacted_demo_keeps_all(monkeypatch, tmp_path):
    monkeypatch.setattr(sent_registry, "REGISTRY_PATH", tmp_path / "reg.json")
    sent_registry.record_sent(email="hr@acme.com", company="Acme", url="u1", mode="live")
    leads = [Lead(company="Acme", title="DA", hr_email="hr@acme.com", url="u1")]
    kept, dropped = sent_registry.filter_uncontacted(leads, live=False)
    assert dropped == 0 and len(kept) == 1
