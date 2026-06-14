"""Node: write_email — LLM personalizes a cold email; template fallback on failure."""
import logging
from app.llm import get_llm
from app.config import USER_PROFILE
from app import events

logger = logging.getLogger("ai-agent.nodes.write")

SYSTEM = (
    "You are a top-tier outbound hiring specialist. Write a cold email that a hiring manager "
    "will actually read. Rules:\n"
    "- ≤120 words total.\n"
    "- Subject line: 6-9 words, specific (e.g. 'Python Data Analyst — 3 Years SQL & Tableau at Fintech'). "
    "NEVER use 'Application for' or 'Regarding'.\n"
    "- Opening: one company-specific hook (mention something from the JD or the company's domain).\n"
    "- Body: map 2-3 concrete JD requirements to the applicant's real skills. Be precise, not generic.\n"
    "- CTA: one soft, low-pressure ask (e.g. 'Would you be open to a 10-minute call?').\n"
    "- Tone: warm, human, professional. No buzzwords, no emojis, no 'I hope this email finds you well'.\n"
    "- Never invent experience, jobs, or certifications the applicant doesn't have.\n"
    "First line must be 'Subject: ...' then a blank line then the body.\n\n"
    "Example:\n"
    "Subject: Data Analyst for HevoData's ETL Pipeline Team\n\n"
    "Hi Priya,\n\n"
    "HevoData's focus on real-time ETL caught my eye — I've spent 3 years building PySpark pipelines "
    "that moved 2TB/day at Razorpay, the same scale you mention in the JD. I also have deep Tableau "
    "experience (10+ client dashboards) and wrote SQL daily for ad-hoc analytics.\n\n"
    "I've attached my resume. Would a quick call this week work to discuss how I can contribute?\n\n"
    "Best,\n{name}\n{email} | {phone}"
)


def _current(state):
    return state["leads"][state["current_index"]]


def _template(lead, profile) -> tuple[str, str]:
    subj = f"{lead.title} — {profile['name']}"
    body = (f"Hi {lead.hr_name or 'there'},\n\n"
            f"I'm interested in the {lead.title} role at {lead.company}. "
            f"My background fits the work described. "
            f"I've attached my resume and would welcome a quick chat.\n\n"
            f"Best,\n{profile['name']}\n{profile['email']} | {profile['phone']}")
    return subj, body


def _split(text: str) -> tuple[str, str]:
    lines = text.strip().splitlines()
    subject, body_start = "", 0
    for i, ln in enumerate(lines):
        if ln.lower().startswith("subject:"):
            subject = ln.split(":", 1)[1].strip()
            body_start = i + 1
            break
    body = "\n".join(lines[body_start:]).strip()
    return subject, body


def write_email_node(state: dict) -> dict:
    rid = state.get("run_id", "")
    lead = _current(state)
    profile = state.get("profile", USER_PROFILE)
    events.emit(rid, {"node": "write", "status": "running",
                      "message": f"Writing email to {lead.company}…"})
    try:
        llm = get_llm(state["provider"], state["api_key"], state["model"])
        sys_prompt = SYSTEM.format(
            name=profile["name"],
            email=profile["email"],
            phone=profile["phone"],
        )
        prompt = (f"{sys_prompt}\n\n"
                  f"Company: {lead.company}\nRole: {lead.title}\n"
                  f"Job description: {lead.description[:800]}\n"
                  f"Raw post text: {(lead.raw_text or '')[:600]}\n"
                  f"Applicant name: {profile['name']}")
        text = llm.invoke(prompt).content
        subject, body = _split(text)
        if not subject or not body:
            subject, body = _template(lead, profile)
    except Exception as e:
        logger.warning("write failed (%s) — template fallback", e)
        subject, body = _template(lead, profile)
    lead.email_subject, lead.email_body, lead.status = subject, body, "drafted"
    events.emit(rid, {"node": "write", "status": "done", "message": f"Drafted: {subject}"})
    return state
