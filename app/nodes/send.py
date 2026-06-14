"""Node: send_email — real SMTP send, then advance the loop index.

Deduplicates by sent_emails: if the same address was already emailed this run,
skip it (a shared hr@bigstaffing.com across many posts won't be emailed twice).
"""
from app.toolkit.email_sender import send_email
from app.toolkit import sent_registry
from app.config import (GMAIL_ADDRESS, GMAIL_APP_PASSWORD, DEMO_RECIPIENT, DAILY_EMAIL_CAP)
from app import events


def _current(state):
    return state["leads"][state["current_index"]]


def send_email_node(state: dict) -> dict:
    rid = state.get("run_id", "")
    lead = _current(state)

    sent_emails = list(state.get("sent_emails", []))
    if lead.hr_email and lead.hr_email in sent_emails:
        lead.status = "skipped"
        lead.note = "duplicate email (already sent this run)"
        events.emit(rid, {"node": "send", "status": "skip",
                          "lead": lead.company, "recipient": lead.hr_email,
                          "message": f"Skipped (duplicate) → {lead.company}"})
        return {**state, "current_index": state["current_index"] + 1}

    demo_to = state.get("demo_recipient", DEMO_RECIPIENT)
    ok = send_email(
        to=lead.hr_email, subject=lead.email_subject, body=lead.email_body,
        gmail_address=GMAIL_ADDRESS, gmail_password=GMAIL_APP_PASSWORD,
        demo_recipient=demo_to, attachment=lead.resume_path,
        daily_cap=DAILY_EMAIL_CAP,
    )
    lead.status = "sent" if ok else "failed"
    sent_count = state["sent_count"] + (1 if ok else 0)
    if ok and lead.hr_email:
        sent_emails.append(lead.hr_email)
        # Persist across sessions so the next run won't re-email this lead.
        # mode="live" only when actually mailing real HR (no demo reroute).
        sent_registry.record_sent(
            email=lead.hr_email, company=lead.company, url=lead.url,
            subject=lead.email_subject, mode="demo" if demo_to else "live",
        )
    events.emit(rid, {"node": "send", "status": "done" if ok else "failed",
                      "lead": lead.company, "recipient": state.get("demo_recipient", DEMO_RECIPIENT) or lead.hr_email,
                      "subject": lead.email_subject, "resume": lead.resume_path,
                      "body": lead.email_body,
                      "message": f"{'Sent' if ok else 'Failed'} → {lead.company}"})
    return {**state, "current_index": state["current_index"] + 1,
            "sent_count": sent_count, "sent_emails": sent_emails}
