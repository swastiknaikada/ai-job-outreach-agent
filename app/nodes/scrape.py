"""Node: scrape_leads — search by skills, fill state['leads'] with Lead objects."""
import logging
from app.state import Lead
from app.toolkit.scrapers import search_leads
from app.toolkit import sent_registry
from app import events

logger = logging.getLogger("ai-agent.nodes.scrape")


def scrape_leads(state: dict) -> dict:
    rid = state.get("run_id", "")
    events.emit(rid, {"node": "scrape", "status": "running", "message": "Searching for leads…"})
    try:
        raw = search_leads(state["skills"], state["location"], limit=10,
                           log_callback=lambda msg: events.emit(rid, {"node": "scrape", "status": "running", "message": msg}))
    except Exception as e:
        logger.warning("scrape failed: %s", e)
        raw = []
    leads = [Lead(company=r["company"], title=r["title"], location=r.get("location", ""),
                  url=r.get("url", ""), description=r.get("description", ""),
                  raw_text=r.get("raw_text", ""),
                  hr_email=r.get("hr_email") or None, hr_name=r.get("hr_name", "")) for r in raw]
    # Cross-session dedupe: drop leads already emailed in a past run (live only).
    live = not state.get("demo_recipient")
    leads, dropped = sent_registry.filter_uncontacted(leads, live=live)
    if dropped:
        events.emit(rid, {"node": "scrape", "status": "running",
                          "message": f"Skipped {dropped} already-contacted lead(s) from past sessions"})
    events.emit(rid, {"node": "scrape", "status": "done",
                      "message": f"Found {len(leads)} leads"})
    # `done` is owned entirely by route_after_pick now, so a 0-lead round can
    # still route to rescrape instead of ending the run prematurely.
    return {**state, "leads": leads, "current_index": 0, "done": False}
