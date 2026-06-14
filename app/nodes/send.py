"""Node: send_email — real SMTP send, then advance the loop index."""
from app.toolkit.email_sender import send_email
from app.config import (GMAIL_ADDRESS, GMAIL_APP_PASSWORD, DEMO_RECIPIENT, DAILY_EMAIL_CAP)
from app import events


def _current(state):
    return state["leads"][state["current_index"]]


def send_email_node(state: dict) -> dict:
    rid = state.get("run_id", "")
    lead = _current(state)
    ok = send_email(
        to=lead.hr_email, subject=lead.email_subject, body=lead.email_body,
        gmail_address=GMAIL_ADDRESS, gmail_password=GMAIL_APP_PASSWORD,
        demo_recipient=DEMO_RECIPIENT, attachment=lead.resume_path,
        daily_cap=DAILY_EMAIL_CAP,
    )
    lead.status = "sent" if ok else "failed"
    sent_count = state["sent_count"] + (1 if ok else 0)
    events.emit(rid, {"node": "send", "status": "done" if ok else "failed",
                      "lead": lead.company, "recipient": DEMO_RECIPIENT or lead.hr_email,
                      "subject": lead.email_subject, "resume": lead.resume_path,
                      "message": f"{'Sent' if ok else 'Failed'} → {lead.company}"})
    return {**state, "current_index": state["current_index"] + 1, "sent_count": sent_count}
