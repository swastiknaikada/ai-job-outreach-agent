# tests/test_resume_tailor.py
from app import resume_tailor


def test_pick_best_resume_by_keyword(sample_resumes):
    best = resume_tailor.pick_best_resume(
        resumes_dir=sample_resumes, job_title="Data Analyst",
        job_description="Looking for Power BI and SQL")
    assert best.name == "data_analyst.html"


def test_pick_best_returns_none_when_empty(tmp_path):
    assert resume_tailor.pick_best_resume(tmp_path, "X", "Y") is None


def test_validate_one_page_true_for_short(tmp_path):
    f = tmp_path / "r.html"
    f.write_text("<html><body>short</body></html>")
    assert resume_tailor.validate_one_page(f) is True


def test_tailor_falls_back_on_overflow(monkeypatch, sample_resumes, fake_llm):
    # Force validate to report overflow -> must return the ORIGINAL base path
    monkeypatch.setattr(resume_tailor, "validate_one_page", lambda p: False)
    base = sample_resumes / "data_analyst.html"
    out = resume_tailor.tailor_resume(
        base_resume=base, job_title="Data Analyst",
        job_description="Power BI", llm=fake_llm)
    assert out == base   # fell back, no broken tailored file returned
