# tests/test_nodes_send.py
from app.toolkit import email_sender


def test_send_routes_to_demo_recipient(monkeypatch, tmp_path):
    sent = {}

    class FakeSMTP:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def starttls(self): pass
        def login(self, u, p): pass
        def send_message(self, msg): sent["to"] = msg["To"]

    monkeypatch.setattr(email_sender.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(email_sender, "LOG_PATH", tmp_path / "log.json")
    ok = email_sender.send_email(
        to="real-hr@company.com", subject="Hi", body="Body",
        gmail_address="me@gmail.com", gmail_password="app-pass",
        demo_recipient="demo@me.com", attachment=None,
    )
    assert ok is True
    assert sent["to"] == "demo@me.com"   # routed to demo, not real HR


def test_daily_cap_blocks(monkeypatch, tmp_path):
    monkeypatch.setattr(email_sender, "LOG_PATH", tmp_path / "log.json")
    email_sender._write_count(email_sender._today(), 50)
    ok = email_sender.send_email(
        to="x@y.com", subject="s", body="b",
        gmail_address="me@gmail.com", gmail_password="p",
        demo_recipient="", attachment=None, daily_cap=50,
    )
    assert ok is False
