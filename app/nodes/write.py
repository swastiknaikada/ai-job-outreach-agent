"""Node: write_email — LLM personalizes a cold email; template fallback on failure."""
import logging
from app.llm import get_llm
from app.config import USER_PROFILE
from app import events

logger = logging.getLogger("ai-agent.nodes.write")

SYSTEM = (
    "You write short, human cold emails for a job applicant. Under 125 words. "
    "Match 2-3 job requirements to real skills. Soft CTA. No 'I hope this finds you well'. "
    "First line must be 'Subject: ...'. Do not invent experience."
)


def _current(state):
    return state["leads"][state["current_index"]]


def _template(lead) -> tuple[str, str]:
    subj = f"Application for {lead.title}"
    body = (f"Hi {lead.hr_name or 'there'},\n\n"
            f"I'm interested in the {lead.title} role at {lead.company}. "
            f"My background in {', '.join(['data', 'Python', 'analytics'])} fits the work. "
            f"I've attached my resume and would welcome a quick chat.\n\n"
            f"Best,\n{USER_PROFILE['name']}\n{USER_PROFILE['email']} | {USER_PROFILE['phone']}")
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
    events.emit(rid, {"node": "write", "status": "running",
                      "message": f"Writing email to {lead.company}…"})
    try:
        llm = get_llm(state["provider"], state["api_key"], state["model"])
        prompt = (f"{SYSTEM}\n\nCompany: {lead.company}\nRole: {lead.title}\n"
                  f"Job description: {lead.description[:800]}\n"
                  f"Applicant: {USER_PROFILE['name']}, {USER_PROFILE['email']}, {USER_PROFILE['phone']}")
        text = llm.invoke(prompt).content
        subject, body = _split(text)
        if not subject or not body:
            subject, body = _template(lead)
    except Exception as e:
        logger.warning("write failed (%s) — template fallback", e)
        subject, body = _template(lead)
    lead.email_subject, lead.email_body, lead.status = subject, body, "drafted"
    events.emit(rid, {"node": "write", "status": "done", "message": f"Drafted: {subject}"})
    return state
