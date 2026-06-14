"""Node: rescrape_leads — re-run the aggregator for fresh leads on a later round.

Called when route_after_pick finds all processed leads exhausted but the email
target hasn't been hit yet. Appends only *new* leads (deduplicated against the
existing pool) and increments scrape_round. If nothing new is added across all
rounds, sets sources_exhausted=True so the loop terminates.
"""
import logging
from app.state import Lead
from app.toolkit.scrapers import search_leads
from app.toolkit import sent_registry
from app.config import MAX_SCRAPE_ROUNDS
from app import events

logger = logging.getLogger("ai-agent.nodes.rescrape")


def rescrape_leads(state: dict) -> dict:
    rid = state.get("run_id", "")
    round_num = state.get("scrape_round", 0) + 1
    events.emit(rid, {"node": "rescrape", "status": "running",
                      "message": f"Rescraping round {round_num}/{MAX_SCRAPE_ROUNDS} for more leads…"})
    try:
        raw = search_leads(state["skills"], state["location"], limit=10, round=round_num,
                           log_callback=lambda msg: events.emit(rid, {"node": "rescrape", "status": "running", "message": msg}))
    except Exception as e:
        logger.warning("rescrape failed: %s", e)
        raw = []

    new_leads = [Lead(company=r["company"], title=r["title"], location=r.get("location", ""),
                      url=r.get("url", ""), description=r.get("description", ""),
                      raw_text=r.get("raw_text", ""),
                      hr_email=r.get("hr_email") or None, hr_name=r.get("hr_name", "")) for r in raw]

    existing_urls = {l.url for l in state["leads"] if l.url}
    fresh = [l for l in new_leads if l.url not in existing_urls]
    # Also drop anyone we've emailed for real in a previous session.
    live = not state.get("demo_recipient")
    fresh, dropped = sent_registry.filter_uncontacted(fresh, live=live)
    if dropped:
        events.emit(rid, {"node": "rescrape", "status": "running",
                          "message": f"Skipped {dropped} already-contacted lead(s) from past sessions"})

    sources_exhausted = state.get("sources_exhausted", False) or len(fresh) == 0
    events.emit(rid, {"node": "rescrape", "status": "done",
                      "message": f"Added {len(fresh)} fresh leads (round {round_num})"})

    return {**state, "leads": state["leads"] + fresh,
            "scrape_round": round_num, "sources_exhausted": sources_exhausted}
