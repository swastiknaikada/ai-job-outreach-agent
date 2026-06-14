"""Node: find_email — discover HR email for the current lead. No email -> skip.

Priority: 1) pre-extracted hr_email from the scraper (LinkedIn), 2) regex from
raw_text, 3) Hunter.io by domain derived from the lead URL.

On skip we advance current_index so the loop can't stall (the graph routes
skip -> pick). route_after_find is bounds-safe and keys off the current lead's
hr_email, so it stays correct whether or not the index was advanced.
"""
from urllib.parse import urlparse
from app.toolkit.email_finder import find_email
from app import events


def _domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lower().lstrip("www.") or ""
    except Exception:
        return ""


def _current(state):
    return state["leads"][state["current_index"]]


def find_email_node(state: dict) -> dict:
    rid = state.get("run_id", "")
    lead = _current(state)
    if lead.hr_email:
        events.emit(rid, {"node": "find_email", "status": "done",
                          "message": f"Email (pre-extracted): {lead.hr_email}"})
        return state
    email = find_email(company=lead.company, raw_text=lead.raw_text, domain=_domain(lead.url))
    if email:
        lead.hr_email = email
        events.emit(rid, {"node": "find_email", "status": "done",
                          "message": f"Email found: {email}"})
        return state
    lead.status = "skipped"
    lead.note = "no verified email"
    events.emit(rid, {"node": "find_email", "status": "skip",
                      "message": f"No email for {lead.company} — skipping"})
    return {**state, "current_index": state["current_index"] + 1}


def route_after_find(state: dict) -> str:
    idx = state["current_index"]
    leads = state["leads"]
    if idx < len(leads) and leads[idx].hr_email:
        return "proceed"
    return "skip"
