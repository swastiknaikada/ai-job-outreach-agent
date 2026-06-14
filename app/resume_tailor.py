"""Resume selection + constrained light tailoring + 1-page validation.

Guardrails (spec decision 5):
- Only the summary line + keyword emphasis may change. Never add jobs/dates/experience.
- After tailoring, validate the result is still one page; if not, fall back to the base resume.
"""
import logging
import re
from pathlib import Path

logger = logging.getLogger("ai-agent.resume_tailor")

# Rough A4 single-page ceiling for plain-text-equivalent length.
ONE_PAGE_CHAR_LIMIT = 4200


def _text_of(path: Path) -> str:
    raw = path.read_text(errors="ignore")
    return re.sub(r"<[^>]+>", " ", raw)  # strip tags for keyword scoring


def pick_best_resume(resumes_dir: Path, job_title: str, job_description: str) -> Path | None:
    resumes_dir = Path(resumes_dir)
    candidates = list(resumes_dir.glob("*.html")) + list(resumes_dir.glob("*.pdf"))
    if not candidates:
        return None
    target = f"{job_title} {job_description}".lower()
    words = set(re.findall(r"[a-z]{3,}", target))

    def score(p: Path) -> int:
        if p.suffix == ".pdf":
            text = p.stem.replace("_", " ").lower()
        else:
            text = _text_of(p).lower()
        return sum(1 for w in words if w in text)

    return max(candidates, key=score)


def validate_one_page(path: Path) -> bool:
    """Heuristic: stripped-text length under the single-page ceiling.

    (For PDFs a real renderer would be better; this length heuristic is the
    safe-by-default check — interview point: 'I validate, then fall back'.)
    """
    try:
        text = _text_of(Path(path))
        return len(text.strip()) <= ONE_PAGE_CHAR_LIMIT
    except Exception:
        return False


def tailor_resume(base_resume: Path, job_title: str, job_description: str, llm) -> Path:
    """Lightly tailor the summary line of an HTML resume. Returns a path.

    On any failure or 1-page overflow, returns the untouched base_resume.
    """
    base_resume = Path(base_resume)
    if base_resume.suffix != ".html":
        return base_resume  # only HTML is safely editable; PDFs sent as-is
    try:
        html = base_resume.read_text(errors="ignore")
        prompt = (
            "Rewrite ONLY the professional summary sentence to emphasize skills "
            f"relevant to this job. Do NOT invent experience, jobs, or dates.\n\n"
            f"Job: {job_title}\n{job_description[:800]}\n\n"
            "Return just the new one-sentence summary."
        )
        new_summary = llm.invoke(prompt).content.strip()
        if not new_summary or len(new_summary) > 400:
            return base_resume
        tailored = base_resume.with_name(base_resume.stem + "_tailored.html")
        # Replace the first <p>...</p> as the summary slot; fall back if none.
        if "<p>" in html:
            html = re.sub(r"<p>.*?</p>", f"<p>{new_summary}</p>", html, count=1, flags=re.S)
        tailored.write_text(html)
        if not validate_one_page(tailored):
            logger.info("Tailored resume overflowed 1 page — falling back to base.")
            return base_resume
        return tailored
    except Exception as e:
        logger.warning("Tailoring failed (%s) — using base resume.", e)
        return base_resume
