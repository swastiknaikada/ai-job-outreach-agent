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
