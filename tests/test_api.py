# tests/test_api.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_upload_resume(tmp_path, monkeypatch):
    import app.main as m
    monkeypatch.setattr(m, "RESUMES_DIR", tmp_path)
    r = client.post("/resumes", files={"file": ("cv.html", b"<html>hi</html>", "text/html")})
    assert r.status_code == 200
    assert (tmp_path / "cv.html").exists()


def test_hunt_returns_run_id(monkeypatch):
    import app.main as m
    monkeypatch.setattr(m, "_run_graph_bg", lambda *a, **k: None)  # don't actually run
    r = client.post("/hunt", json={"skills": "Python", "location": "Pune",
                                   "provider": "opencode", "api_key": "k", "model": "m"})
    assert r.status_code == 200
    assert "run_id" in r.json()


def test_manual_send(monkeypatch):
    import app.main as m
    monkeypatch.setattr(m, "send_email", lambda **kw: True)
    r = client.post("/send", json={"to": "hr@x.com", "subject": "s", "body": "b",
                                   "resume_path": ""})
    assert r.status_code == 200
    assert r.json()["sent"] is True
